set -u
if ! command -v clang || ! command -v python3; then apt-get update -qq && apt-get install -y clang python3;fi
asset() { curl -fLsS --retry 2 "https://github.com/$1/releases/download/$2/$3" -o "$3" && tar xf "$3" && return 0; return 1; }
asset bytecodealliance/wasmtime v51.0.0 wasmtime-v51.0.0-x86_64-linux.tar.xz && cp wasmtime-*/wasmtime . && ./wasmtime --version
asset wasmerio/wasmer v7.6.0 wasmer-linux-amd64.tar.gz && cp bin/wasmer . && ./wasmer --version && ./wasmer run --help |grep -E -- '--llvm|--cranelift'
if ! command -v wat2wasm; then
 asset WebAssembly/wabt 1.0.37 wabt-1.0.37-ubuntu-20.04.tar.gz && cp wabt-*/bin/wat2wasm .
fi
if ! command -v wat2wasm && ! test -f ./wat2wasm; then apt-get update -qq && apt-get install -y wabt;fi
asset WebAssembly/wasi-sdk wasi-sdk-25 wasi-sdk-25.0-x86_64-linux.tar.gz
curl -fLsS --retry 2 https://codeload.github.com/eembc/coremark/tar.gz/96a71e474305e2ba177bcc5427a46f5429582bc8 -o cm.tar.gz && tar xf cm.tar.gz
clang --version || true
ls /opt
