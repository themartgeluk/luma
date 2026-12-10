# Native C backend and runtime foundation

The current production native compiler still uses the shared Python lexer/parser/IR, emits C11 for the supported scalar subset, and invokes an installed Clang or GCC-compatible compiler. The resulting executable does not need Python, the LUMA package or the original source file at runtime.

The separate C11 runtime foundation is under `native/runtime/`. Build and test it with:

```sh
cmake -S native/runtime -B build/native-runtime
cmake --build build/native-runtime
ctest --test-dir build/native-runtime --output-on-failure
```

It provides tagged values, heap strings/lists/objects, a native function value, explicit roots, a tracing collector and memory diagnostics. It is not yet linked into the generated programs, and it does not yet execute LUMA bytecode. Do not infer full collection/function/module support in native applications from the existence of this library.

Install a native C compiler: GCC on Linux, Apple Clang on macOS, or an available Windows C toolchain. The existing backend targets the host only; cross-compilation is not implemented.
