# Native C backend and VM

The native backend lowers the shared LUMA frontend and IR to a compact bytecode instruction stream, emits a C11 translation unit, and links it with the standalone runtime, VM and native core standard library. The resulting executable runs without Python, the LUMA Python package, or the original source file after linking.

## Runtime ownership

- `native/runtime/luma_runtime.c/.h` own tagged values, heap objects, allocation, mark/sweep collection, roots, collection primitives, native/plugin calls and runtime errors.
- `native/runtime/luma_vm.c/.h` own bytecode verification/execution, operand stack, frames and lexical environments.
- `native/runtime/luma_stdlib.c/.h` register the runtime-provided core builtins as ordinary native function values in the VM globals. They do not access private VM frame structures.
- VM stack slots and globals are GC roots for the duration of execution. `luma_call` makes rooted copies of callback arguments for the entire native callback.

The generated translation unit exports:

```c
int luma_program_run(LumaRuntime *runtime);
```

It also provides a default `main` that creates and destroys a runtime. Embedding applications can compile generated C with `-DLUMA_NO_MAIN`, create a runtime, register trusted native plugins through the versioned `LumaPluginAPI`, seal the plugin registry, and call `luma_program_run(runtime)`.

## Native core builtins

The VM currently installs these interpreter-compatible core builtins:

- `type(value)`
- `length(value)` for strings, lists and objects
- `number(value)` for numbers, booleans and supported numeric strings
- `range(stop)`, `range(start, stop)`, `range(start, stop, step)` with a one-million-element cap and safe-integer arguments
- `clock()` returning Unix seconds
- `input(prompt?)` reading one line from standard input

Example program: `examples/native-builtins.luma`

```luma
let values = range(1, 7, 2)
say type(values)
say length(values)
say values[1]
say number("42")
say length("héllo")
```

Expected output:

```text
list
3
3
42
5
```

The `say expression` statement is emitted as a VM output instruction. The callable interpreter form `say(...)`, `text(value)`, `random(...)`, and `std.*` modules are not yet part of the native builtin set. In particular, do not assume the interpreter's full recursive collection-to-text formatting or standard-library modules are available in a standalone build.

## Supported native language profile

The native backend currently supports the implemented scalar operations, list/object literals and indexing/mutation, top-level and nested named functions, function values, closures, recursion, and host-registered native/plugin calls. The compiler deliberately rejects unsupported IR rather than approximating it. Default/named arguments and imports/modules remain unsupported in native compilation.

The Python interpreter remains the semantic compatibility reference. New native builtins are accepted only when their observable behavior can be compared against that reference; unsupported conversions or collection operations must report a runtime error rather than return a plausible but incorrect value.

## Build artifacts

Debug builds retain the generated VM instruction translation unit under `dist/.luma/` (or beside a custom output under its `.luma` subdirectory). Each instruction carries the LUMA source line used for runtime diagnostics. Release builds use optimized host C compilation.

CMake build and test commands:

```bash
cmake -S native/runtime -B build/native-runtime
cmake --build build/native-runtime --config Release
ctest --test-dir build/native-runtime -C Release --output-on-failure
```

The runtime, VM and standard-library C sources/headers are included in source distributions and wheel data files under `share/luma/native/runtime`. The compiler verifies that all required source files exist before invoking the host C compiler.
