# Native compiler architecture

LUMA keeps its tree-walking Python interpreter as the compatibility backend. Native compilation shares the lexer, parser, AST and source-independent IR, then emits bytecode for a C11 VM.

Pipeline: lexer -> parser -> AST -> source-independent IR -> conservative IR optimization -> native VM bytecode emission -> C11 host program -> host C compiler -> standalone executable.

The C backend emits a compact instruction stream consumed by `native/runtime/luma_vm.c`. The VM uses the public C11 value/runtime API for strings, objects, calls, garbage-collection roots and plugin dispatch. The runtime-provided core builtins are registered by `native/runtime/luma_stdlib.c`. Generated executables statically compile these C sources into the program and do not need Python or the LUMA package at execution time.

## Supported native profile

- nil, boolean, numeric and UTF-8 string literals;
- scalar bindings, assignment and compound arithmetic assignment;
- arithmetic, comparisons, logical operators and unary operators;
- `say expression` output, if/otherwise, while/repeat, break and continue;
- list/object literals, property access, indexing and mutation;
- top-level and nested named functions, required positional arguments, recursion, function values and lexical closures;
- native core builtins `type`, `length`, `number`, `range`, `clock` and `input`;
- calls to trusted host-registered native/plugin functions.

The native core builtin subset is documented in [native backend](native-backend.md). The interpreter's `std.*` modules, `text`, `random`, callable `say(...)`, imports and module initialization are not yet native-compatible. Default/named arguments remain unsupported. The native VM is not the complete interpreter language surface; unsupported IR is rejected during compilation or by a clear runtime diagnostic.

An embedding host can create a `LumaRuntime`, register trusted native callbacks, seal the plugin registry, and call the generated `luma_program_run(runtime)` entry point. The generated default `main` creates its own runtime for ordinary standalone executables.

The runtime ABI v2 is authoritative for the current VM. The earlier Phase 13 ABI v1 branch is a separate, unmerged historical branch and is not linked into Phase 22/23 executables. See [the Phase 23 runtime audit](../native-runtime-unification-phase23.md).
