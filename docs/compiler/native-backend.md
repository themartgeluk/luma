# Native C backend and VM

The native backend emits a compact LUMA bytecode instruction stream as a C11 translation unit. It compiles that translation unit together with the shared C11 runtime and stack VM. The final output is a real host executable containing the runtime and VM; it has no dependency on Python, the LUMA Python package, or the original `.luma` file after linking.

The native VM is implemented in `native/runtime/luma_vm.c` and described by `native/runtime/luma_vm.h`. Its stack values, global environment, strings, property lookup and native calls use the shared `LumaRuntime` API. VM stack slots and globals are registered as GC roots for the duration of execution. Runtime failures include the original LUMA source line recorded on each instruction.

The generated translation unit exports:

```c
int luma_program_run(LumaRuntime *runtime);
```

It also provides a default `main` that creates and destroys a runtime. Embedding applications can compile the generated C with `-DLUMA_NO_MAIN`, create a runtime themselves, register trusted native plugins through `LumaPluginAPI`, seal the plugin registry, and call `luma_program_run(runtime)`. This allows compiled LUMA code to call expressions such as `plugins.math_tools.add(19, 23)` using the native host API.

The backend is deliberately fail-closed. It currently accepts the native profile documented in [compiler architecture](architecture.md). User-defined functions, closures, imports/modules, collection literals and general standard-library calls remain unsupported by native compilation. Use `luma run file.luma` for the full Python interpreter feature set.

Debug builds retain the generated VM instruction translation unit under `dist/.luma/` (or beside a custom output under its `.luma/` subdirectory). Each instruction carries the source line used for runtime diagnostics. Release builds use optimized host C compilation.

The runtime and VM C sources are included in source distributions and wheel data files under `share/luma/native/runtime`. The compiler locates them from either a source checkout or the installed data directory.