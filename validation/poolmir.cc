// Copyright (C) 2021-2026 the DTVM authors. All Rights Reserved.
// SPDX-License-Identifier: Apache-2.0

#include "compiler/context.h"
#include "compiler/mir/function.h"
#include "compiler/mir/module.h"
#include "compiler/mir/pass/dead_basicblock_elim.h"
#include "compiler/mir/pass/dwasm_gas_batch.h"
#include "compiler/mir/pass/peephole.h"
#include "compiler/mir/pass/verifier.h"
#include "compiler/wasm_frontend/wasm_mir_compiler.h"
#include "runtime/isolation.h"
#include "runtime/module.h"
#include "runtime/runtime.h"
#include "zetaengine.h"

#include "llvm/Support/raw_ostream.h"

#include <gtest/gtest.h>

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <string>
#include <thread>
#include <utility>
#include <vector>

using namespace COMPILER;
using zen::common::ErrorCode;
using zen::common::RunMode;
using zen::common::TypedValue;
using zen::common::UntypedValue;
using zen::common::WASMType;
using zen::runtime::CodeEntry;
using zen::runtime::Instance;
using zen::runtime::Isolation;
using zen::runtime::Module;
using zen::runtime::Runtime;
using zen::runtime::RuntimeConfig;
using zen::runtime::TypeEntry;

namespace {

void finishLitmus(MFunction &F) {
#ifdef NDEBUG
  F.detachFromPool();
#else
  (void)F;
#endif
}
struct MirCompileResult {
  std::string Dump;
  uint32_t NumBlocks = 0;
  uint32_t NumBatched = 0;
  bool VerifiedBeforePeep = false;
  bool VerifiedAfterDCE = false;
};

MirCompileResult compileFuncToMIR(const std::vector<uint8_t> &WasmBytes,
                                  const char *ExportName,
                                  bool DisableMemMap = false) {
  RuntimeConfig Cfg;
  Cfg.Mode = RunMode::InterpMode; // Load module without running JIT yet
  Cfg.DisableWasmMemoryMap = DisableMemMap;
#ifdef ZEN_ENABLE_BUILTIN_WASI
  Cfg.DisableWASI = true;
#endif
  auto RT = Runtime::newRuntime(Cfg);
  EXPECT_NE(RT, nullptr);
  auto ModRet = RT->loadModule("test_mir", WasmBytes.data(), WasmBytes.size());
  EXPECT_TRUE(bool(ModRet));
  zen::runtime::Module *WasmMod = *ModRet;

  uint32_t ExportFuncIdx = 0;
  EXPECT_TRUE(WasmMod->getExportFunc(ExportName, ExportFuncIdx)) << ExportName;
  const uint32_t InternalIdx = ExportFuncIdx - WasmMod->getNumImportFunctions();

  WasmFrontendContext Ctx(*WasmMod);
  Ctx.initialize();
  MModule MMod(Ctx);
  buildAllMIRFuncTypes(Ctx, MMod, *WasmMod);
  TypeEntry *FT = WasmMod->getFunctionType(ExportFuncIdx);
  CodeEntry *CE = WasmMod->getCodeEntry(ExportFuncIdx);
  Ctx.setCurFunc(InternalIdx, FT, CE);

  MFunction MFunc(Ctx, InternalIdx);
  MFunc.setFunctionType(MMod.getFuncType(InternalIdx));
  FunctionMirBuilder Builder(Ctx, MFunc, false);
  EXPECT_TRUE(Builder.compile(&Ctx));

  MirCompileResult Res;
  Res.NumBatched = Builder.getNumBatchedGasLoops();
  {
    std::string Errs;
    llvm::raw_string_ostream ErrOS(Errs);
    MVerifier V1(MMod, MFunc, ErrOS);
    Res.VerifiedBeforePeep = V1.verify();
    EXPECT_TRUE(Res.VerifiedBeforePeep) << ExportName << " pre-peep: " << Errs;
  }

  MIRPeephole Peep;
  Peep.runOnMFunction(MFunc);
  DeadMBasicBlockElim DCE;
  DCE.runOnMFunction(MFunc);

  {
    std::string Errs;
    llvm::raw_string_ostream ErrOS(Errs);
    MVerifier V2(MMod, MFunc, ErrOS);
    Res.VerifiedAfterDCE = V2.verify();
    EXPECT_TRUE(Res.VerifiedAfterDCE) << ExportName << " post-DCE: " << Errs;
  }

  Res.NumBlocks = MFunc.getNumBasicBlocks();
  llvm::raw_string_ostream OS(Res.Dump);
  MFunc.print(OS);
  finishLitmus(MFunc);
  return Res;
}

 }
#include <fstream>
TEST(Pool, DeterministicMir){
  std::ifstream Names("cases"); std::string Name; while (Names >> Name) {
    std::ifstream In(std::string("pool/")+Name+".wasm", std::ios::binary);
    std::vector<uint8_t> Bytes{std::istreambuf_iterator<char>(In),{}};
    ASSERT_FALSE(Bytes.empty());
    for(bool Soft: {false,true}){
      auto Dump=compileFuncToMIR(Bytes,"run", Soft).Dump;
      ASSERT_FALSE(Dump.empty());
      std::ofstream(std::string(getenv("LABEL"))+Name+(Soft?".soft":".guarded")) << Dump;
      for(int j=0;j<4;++j) {
        std::string D[4];
        std::vector<std::thread> Threads;
        for (int i=0;i<4;++i)
          Threads.emplace_back([&,i]{D[i]=compileFuncToMIR(Bytes,"run",Soft).Dump;});
        for(auto &T: Threads)T.join();
        for(auto &X:D) ASSERT_EQ(X,Dump);
      }
    }
  }
}
