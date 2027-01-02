set -eu
root="$PWD"
cd coremark-96a*
args=(-O3 -DITERATIONS=400000 -DPERFORMANCE_RUN=1 -DSEED_METHOD=SEED_VOLATILE -DMEM_METHOD=MEM_STATIC '-DFLAGS_STR="O3"' -Iposix -I. core_main.c core_util.c core_matrix.c core_state.c core_list_join.c posix/core_portme.c)
clang "${args[@]}" -march=native -o "$root/nativecm"
"$root"/wasi-sdk-25*/bin/clang -Wl,-z,stack-size=1048576 "${args[@]}" -o "$root/cm.wasm"
sha256sum "$root/cm.wasm"
