# Native C backend

The initial backend emits C11 and invokes an installed Clang or GCC-compatible compiler. This keeps machine-code generation, register allocation, object formats, ABI details and platform linking in mature toolchains rather than reimplementing them in LUMA. Generated C is temporary; the final output is a real platform executable.

The backend is deliberately fail-closed. It currently accepts the scalar operations documented in architecture.md. Unsupported constructs fail with a source filename, line and column. The executable has no dependency on the original .luma file or LUMA Python package after linking. Debug builds use `-g`, retain the generated C translation unit under `dist/.luma/` (or beside a custom output under its `.luma/` subdirectory), and emit `#line` mappings to the original source path. This makes native debugger symbols/source locations inspectable, although a LUMA-specific debugger adapter is not yet provided.

Install a native C compiler: GCC on Linux, Xcode Command Line Tools (Clang) on macOS, or an available MinGW-w64/LLVM toolchain on Windows. The current build targets the host platform only; it does not cross-compile.


## Native plugin host foundation (Phase 18)

The C11 runtime is now present on the plugin branch under `native/runtime/`. Its runtime ABI is version 2 and its plugin host API is version 1. Trusted embedding hosts can grant capabilities, explicitly register C callbacks under `plugins.<plugin_id>.<function>`, seal the plugin namespace, and invoke registered functions through `luma_call`. Argument bounds and capability grants are checked at call time; revoking a capability blocks subsequent calls. Sealed plugin namespace objects are read-only.

This is still a standalone C library. It is not linked into the generated C backend, there is no native VM/property-access implementation, no dynamic library loader, and no package-to-native-plugin loader. See [Native Plugin Host API](../native-plugin-api.md).