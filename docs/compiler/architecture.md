# Native compiler architecture (0.8)

LUMA keeps its tree-walking Python interpreter as the compatibility backend. Native compilation is an additional backend that shares the same lexer, parser, AST and source-independent IR.

Pipeline: lexer -> parser -> AST -> source-independent IR -> conservative IR optimization -> native VM bytecode emission -> C11 host program -> host C compiler -> standalone executable.

The C backend no longer translates each scalar LUMA expression directly into a C expression. It emits a compact instruction stream consumed by the C11 stack VM in `native/runtime/luma_vm.c`. The VM uses the shared C11 value/runtime implementation for strings, objects, calls, garbage-collection roots and plugin dispatch. Generated executables statically compile the VM and runtime sources into the program; they do not need Python or the LUMA package at execution time.

The currently supported native language profile includes:
- nil, boolean, numeric and string literals;
- scalar bindings, assignment and compound arithmetic assignment;
- arithmetic, comparisons, logical operators and unary operators;
- output, if/otherwise, while/repeat, break and continue;
- property access and calls to host-registered native/plugin functions.

User-defined LUMA functions, closures, modules/imports, collection literals and general standard-library calls are not yet native-compatible. The native VM is a real execution engine, but it does not yet implement the full interpreter language surface. Unsupported IR is rejected during compilation rather than approximated.

An embedding host can create a `LumaRuntime`, register trusted native callbacks, seal the plugin registry, and call the generated `luma_program_run(runtime)` entry point. The generated default `main` creates its own runtime for ordinary standalone executables.