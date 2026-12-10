# Native C backend

The initial backend emits C11 and invokes an installed Clang or GCC-compatible compiler. This keeps machine-code generation, register allocation, object formats, ABI details and platform linking in mature toolchains rather than reimplementing them in LUMA. Generated C is temporary; the final output is a real platform executable.

The backend is deliberately fail-closed. It currently accepts the scalar operations documented in architecture.md. Unsupported constructs fail with a source filename, line and column. The executable has no dependency on the original .luma file or LUMA Python package after linking. Debug builds use `-g`, retain the generated C translation unit under `dist/.luma/` (or beside a custom output under its `.luma/` subdirectory), and emit `#line` mappings to the original source path. This makes native debugger symbols/source locations inspectable, although a LUMA-specific debugger adapter is not yet provided.

Install a native C compiler: GCC on Linux, Xcode Command Line Tools (Clang) on macOS, or an available MinGW-w64/LLVM toolchain on Windows. The current build targets the host platform only; it does not cross-compile.
