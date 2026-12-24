# Change: Wave 11 verification, formal proofs, GDB JIT bisect, and Wasm 2.0/3.0 workload

- **Status**: Verified
- **Date**: 2026-12-24
- **Tier**: Light

## Overview

Upgrade DTVM's verification, formal proof, live JIT disassembly capture, and
benchmark infrastructure to cover Wave 10–11 features (`#728`, `#729`, `#731`):

1. **`tools/wasm_asm_bisect.py` (`capture_gdb_jit_disasm`)**: capture anonymous
   executable JIT code mappings before `RT->unloadModule(Mod)` / `~Module`
   unmaps them (prior `b exit` / `b _exit` breakpoints fired after unmap).
2. **`src/tests/wasm_opt_diff_tests.cpp`**: add differential parity tests for
   `#729` (`extended-const` pure & wrapping 32/64 arith, `typed-select` `0x1c`
   across all 4 types + inside loops, `mutable-globals` exports), `#728`
   (`SoftMemCheck` static `min_size` elimination & `(memory 0)` / `INT32_MAX` /
   `2^32` boundary parity), and `#731` (deterministic loop + const-arg
   `WasmInliner` parity). Uses `zen::common::getError(...).getCode()` strictly
   for dWasm compatibility.
3. **`tests/fuzz/wasm_diff_fuzz.py`**: extend `--wasm2` generation with
   `typed-select` (`0x1c` across `i32`/`i64`/`f32`/`f64` + inside a loop) and
   `extended-const` global/data initializers (`--enable-extended-const` for
   WABT validation).
4. **`tests/formal/verify_compiler_proofs.py`**: add three zero-dependency
   pure-Python bit-vector proofs citing LLVM `selectAddr`, Cranelift `Amode`, and
   the Wasm 3.0 spec:
   - `x86_const_index_disp_folding`
   - `mem_65536_pages_bounds`
   - `extended_const_wrapping_arith`
5. **`benchmarks/workloads/wasm2_signext_select`**: add clean-room Apache-2.0
   workload exercising `i32.extend8_s`, `i32.extend16_s`, `i64.extend32_s`,
   `typed-select` (`0x1c`), and `extended-const` global/data offsets, registered
   under `catalog.json` `"wasm2"` preset while preserving Git LFS pointer
   compatibility in `test_harness.py` (`lfs: false` CI).

## Scope & Determinism

- Zero changes to production C/C++ runtime/compiler code (`src/` touched only
  in `src/tests/wasm_opt_diff_tests.cpp`).
- Preserves strict Wasm 1.0 MVP validation for the 9 existing MVP workloads.
- Preserves determinism across all engines and bit-exact IEEE-754 payloads for
  `f32`/`f64` typed-select via `reinterpret`.

## Verification

- `tools/tests/test_wasm_asm_bisect.py`: 12/12 PASS; live `capture_gdb_jit_disasm` vs `/tmp/dtvm-w11-base/dtvm` (`f0a78eb`): `blake3_compress/singlepass` (452 lines, 442 insns), `blake3_compress/multipass` (527 lines, 506 insns), `keccak256/singlepass` (674 lines, 660 insns), `keccak256/multipass` (1668 lines, 1654 insns).
- `tests/formal/verify_compiler_proofs.py`: 33/33 proofs PASS (`2826105` bit-vector checks), `--unittest` 2/2 PASS.
- `tests/fuzz/wasm_diff_fuzz.py`: unit tests 10/10 PASS (20 seeds `wasm-validate --enable-extended-const`); live `--wasm2 --rounds 20` 100/100 executions PASS across 5 engines (0 mismatches).
- `benchmarks/workloads/build_workloads.py --verify --dtvm /tmp/dtvm-w11-base/dtvm --modes interp,singlepass,multipass-G,lazy-G-MT --require-runtime`: 11/11 workloads PASS (incl. `wasm2_signext_select` 515 B); `test_harness.py` 39/39 PASS (including simulated `lfs: false` for `swap_pool_non_dtvm_O2.wasm`); `run.py --selftest` OK.
- `wasmOptDiffTests` (all 5 configs under `flock /tmp/dtvm-bench.lock`, `-j2`, `ccache`, LLVM 15):
  - Release (`MULTIPASS=ON, SINGLEPASS=ON, DWASM=OFF`): 23/23 PASS (2200 fuzz executions across 10 engines) — verified before moving `#endif // ZEN_ENABLE_DWASM` above `runStatefulSequenceOnEngine` (identical non-dWasm code).
  - Release (`SINGLEPASS_JIT=OFF, DWASM=OFF`): 23/23 PASS (1760 fuzz executions across 8 engines) — verified before the `#endif` move.
  - Debug (`DWASM=ON`): 20/20 PASS (2200 fuzz executions across 10 engines; includes `SoftMemCheckStaticMinSizeParity`, `WasmInlinerConstLoopParity`, `DWasmRejectsWave11Proposals`).
  - Release+ASan (`ASAN_OPTIONS=detect_leaks=1`): 23/23 PASS (2200 fuzz executions across 10 engines, 0 leaks, 0 ASan errors).
  - Debug (`DWASM=OFF`): 23/23 PASS (2200 fuzz executions across 10 engines).

## Checklist

- [x] `tools/wasm_asm_bisect.py` & `tools/tests/test_wasm_asm_bisect.py` updated
- [x] `src/tests/wasm_opt_diff_tests.cpp` expanded
- [x] `tests/fuzz/wasm_diff_fuzz.py` expanded
- [x] `tests/formal/verify_compiler_proofs.py` expanded
- [x] `benchmarks/workloads/wasm2_signext_select` added & registered in `catalog.json`
- [x] Verification matrix completed
