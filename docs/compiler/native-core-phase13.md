# Phase 13 — Native core implementation plan and status

## Repository inspection (1.2.0)

The existing language frontend is implemented in Python: `lexer.py` creates tokens, `parser.py` builds the shared AST in `ast_nodes.py`, and `ir.py` lowers that AST into source-mapped IR. The interpreter in `interpreter.py` evaluates the AST using parent-linked `Environment` instances. Runtime values are ordinary Python values; user functions close over an environment, and built-ins are Python callables.

The existing native compiler is not a native LUMA runtime. `compiler.py` accepts a deliberately restricted IR subset, emits C11 source, then invokes a host C compiler. Its executable has no Python runtime dependency, but the build frontend itself requires the installed Python package. The accepted subset is scalar bindings, arithmetic, comparisons, logical operations, output, branches, while/repeat, break and continue. User functions, collections, modules, imports, interpolation and standard-library calls are rejected.

Python is also used by LUMA AI/data/ML/vector features, the package manager, Studio, UI, game and web/server tooling. Some features delegate to Tkinter, PySide6, SQLite and host libraries. Replacing the language execution engine does not automatically port these application subsystems.

## Implementation plan

1. **Native runtime ABI and memory model** — establish a C11 runtime library with tagged values, strings, lists, objects, native-call values, explicit roots and a tracing collector. Keep the public ABI small and versioned.
2. **Bytecode and VM** — define a stable internal bytecode format, stack frames, lexical environments/closures, source maps and deterministic runtime errors. Add a VM test suite before making it the default backend.
3. **Compiler bridge** — keep the current lexer/parser/AST/IR as the single source frontend while adding a lowering path from the existing IR to bytecode. Do not fork the grammar or silently accept unsupported constructs.
4. **Native modules and standard library** — add module loading, a capability-aware filesystem API, strings/math/collections/JSON/time/random/system modules and then networking.
5. **Native CLI and distribution** — add a standalone compiler driver after the frontend is ported; keep `luma build` as a Python-assisted build command until that replacement exists. Package the runtime into produced binaries.
6. **Cross-platform and parity** — verify Linux, macOS and Windows builds; compare interpreter and VM behavior using shared conformance fixtures.
7. **Self-hosting** — port lexer, parser, AST, IR, optimizer, bytecode emitter and build driver in stages; require a reproducible bootstrap build and compiler self-check before claiming self-hosting.

## Memory model

The initial C runtime uses a non-moving mark-and-sweep collector. Heap objects are tracked by the runtime; host/native code must register addresses of live `LumaValue` slots with the explicit root stack. Lists and objects are traced recursively. This avoids reference-count cycles and avoids exposing ownership transfers in LUMA syntax. The collector is stop-the-world and single-threaded for now. Any future VM must root its operand stack, globals, active frames, temporary native arguments and module cache before an allocation can trigger collection.

The runtime tracks object count and managed heap bytes. It does not claim thread safety, incremental collection, finalizers, weak references or hard real-time pause bounds. Allocation failures and invalid collection accesses are reported through the runtime error slot.

## Native extension preparation

`native/runtime/luma_runtime.h` declares ABI version 1 and a deliberately small initialization descriptor. It is preparation only: there is no dynamic loader, module registry policy, plugin discovery, sandbox, or compatibility guarantee beyond the explicitly versioned ABI constant yet. A production plugin ABI must define ownership/rooting, threading, capability permissions, symbol visibility, error lifetime and ABI negotiation before loading third-party code.

## Self-hosting stages

- A: use the current Python frontend with the native runtime and shared conformance fixtures.
- B: implement LUMA data structures and source scanning in LUMA; compare token streams against the Python lexer.
- C: implement parser and AST construction in LUMA; compare serialized ASTs.
- D: port IR lowering and optimizer; compare IR dumps.
- E: implement bytecode emission and a LUMA-based build driver.
- F: bootstrap: compile compiler version N with version N-1, compile N again with itself, and compare deterministic artifacts and test results.

Self-hosting is not achieved by this phase's runtime library. The compiler frontend and build orchestration still require Python.

## Current status

The native runtime library is an independently buildable C11 component. It is not yet connected to `compiler.py`, and the current C backend remains the only production native application backend. Therefore the only LUMA programs that can currently be distributed without Python are programs accepted by that existing scalar C backend. The new heap value API, GC, VM, module loader and native standard library are foundations, not completed language execution features.
