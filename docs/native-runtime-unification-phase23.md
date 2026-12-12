# Phase 23 — Native runtime unification and standard-library integration

## Executive decision

The Phase 22 runtime/VM chain is the authoritative implementation for continued native execution. Phase 13 is a parallel, earlier runtime foundation on a separate draft branch, not a second runtime linked into the Phase 22 build. Do not merge the Phase 13 branch wholesale or maintain two runtime libraries in one executable. Preserve it as historical work until its useful API/test ideas have been reconciled.

Phase 23 uses a staged migration: retain the Phase 22 ABI v2 runtime and VM, formalize their public boundary, add a native builtin registration layer, and document the ABI v1-to-v2 compatibility boundary. No ABI downgrade or superficial wrapper is planned.

## Repository and branch inspection

Repository default branch: `main`.

Relevant open draft PR chain observed at the start of Phase 23:

| PR | Branch | Base | Role |
|---|---|---|---|
| #5 | `phase-13-native-core` | `main` | Separate C11 value/runtime/GC foundation |
| #6 | `phase-14-advanced-language-features` | `phase-13-native-core` | Interpreter language features; native backend remains fail-closed |
| #7 | `phase-15-reliability-quality` | `main` | Reliability and CI foundation |
| #8 | `phase-16-package-ecosystem` | `phase-15-reliability-quality` | Package manager and Cloudflare registry branch |
| #9 | `phase-17-integration-audit` | `phase-16-package-ecosystem` | Package/quality integration fixes |
| #10 | `phase-18-plugin-system` | `phase-17-integration-audit` | ABI v2 runtime, plugin host and VM |
| #11 | `phase-19-native-functions` | `phase-18-plugin-system` | Native user-defined functions |
| #12 | `phase-20-native-collections` | `phase-19-native-functions` | Lists and objects |
| #13 | `phase-21-native-stdlib` | `phase-20-native-collections` | UTF-8 string/list operations |
| #14 | `phase-22-function-values-closures` | `phase-21-native-stdlib` | Function values, closures and bytecode verifier |

These PRs were open, draft, and unmerged when inspected. Phase 14 and Phase 16 are predecessor branches in the historical chains; Phase 16 is the base of Phase 17. PRs #6 and #8 are open draft PRs, but their chains are separate from the Phase 15–22 branch ancestry. Phase 13/14 and Phase 15–22 are not one linear ancestry. Do not infer integration merely from similarly named files or features.

Phase 22's head at inspection: `ed43ab39f778cebf2faf885598503db0a5d79572`.

## Phase 14 language-feature integration boundary

A follow-up branch audit confirms that PR #6 (`phase-14-advanced-language-features`) is **not an ancestor** of the Phase 15–24 chain. Phase 14 remains based on the separate Phase 13 branch; Phase 15 starts from `main`, and Phase 18–24 descend from the Phase 15/16/17 chain.

This is not only a branch-label difference. PR #6 changes shared frontend/runtime files including `ast_nodes.py`, `lexer.py`, `tokens.py`, `parser.py`, `interpreter.py`, `compiler.py`, `ir.py`, `runtime.py`, and `cli.py`. Later ABI-v2 work independently changes `compiler.py`, `interpreter.py`, the native runtime/VM and their tests. A wholesale merge or blind cherry-pick risks overwriting either the Phase 14 language semantics or the ABI-v2 native execution path.

Consequences:

- Phase 14's type annotations/checker, structs, enums, interfaces, match and structured interpreter error handling are not automatically present in the Phase 23/24 branch chain.
- Phase 23's native VM/stdlib work does not establish native support for Phase 14 constructs. Unsupported native constructs must continue to fail closed.
- Preserve Phase 14 as a feature source to reconcile deliberately. Port or merge its frontend/interpreter changes with explicit conflict resolution against the ABI-v2 compiler/runtime, then run both Phase 14's advanced-language tests and the complete Phase 18–24 native/compiler/package/installer suites.
- Do not claim that all Phase 14 features are part of the current installer simply because the installer bundles the Phase 23 runtime.

The correct next integration task is a dedicated language-feature reconciliation branch, not merging PR #6 wholesale into the installer branch.

## Runtime comparison

| Area | Phase 13 branch (PR #5) | Phase 22 chain (PR #14) | Phase 23 decision |
|---|---|---|---|
| Value representation | Tagged `LumaValue`, ABI v1; nil/bool/number/string/list/object/native callback | Tagged `LumaValue`, ABI v2; adds plugin-function and GC-managed LUMA function values | ABI v2 is authoritative |
| Strings | GC-managed byte strings | Same object model, plus UTF-8 code-point length/index/concat | Keep v2 representation; make byte/code-point semantics explicit |
| Lists/objects | GC-managed dynamic list and hash-map objects | Same public model, plus concat, indexing/mutation and frozen namespaces | Keep v2 APIs; add missing operations deliberately |
| Functions/closures | Native callback values only; no bytecode VM function values | GC-managed bytecode function objects with captured lexical environments | Keep v2 closure model |
| Garbage collection | Mark/sweep over string/list/map objects and explicit roots | Mark/sweep extended to function closure environments and plugin namespaces | One collector in `luma_runtime.c` |
| Allocation/ownership | Runtime-owned objects; callers root values across allocating operations | Same model, with VM stack/globals and call arguments rooted; explicit host roots | Document roots as borrowed slot addresses, not copied ownership |
| Native calls | `LumaNativeFn` callback and `luma_call` | Same callback signature plus plugin callback bindings, capability checks and call limits | Preserve callback ABI; formalize builtin contract separately from plugin ABI |
| Errors | Runtime error buffer and boolean call result | Same runtime error buffer, VM source-line diagnostics and plugin errors | Keep runtime error as the failure channel |
| VM/stack | No bytecode VM in the Phase 13 runtime branch | Bounded 4096-value operand stack, 256 LUMA frames, bytecode verifier | Keep VM separate from heap/runtime internals |
| Plugin ABI | No Phase 18 plugin API | Runtime ABI v2; size-versioned plugin API v1, capability checks, sealed namespaces | Keep plugin ABI distinct and versioned |
| Roots/cleanup | Explicit root stack | Explicit roots plus VM stack, globals and frame cleanup | Keep one root stack; add tests around builtins and VM |
| Init/shutdown | Runtime constructor/destructor | Runtime constructor also creates/roots plugin namespace; destructor collects and frees plugin metadata | Keep v2 lifecycle; test partial-init failures |

### Important structural finding

Both branches contain files named `native/runtime/luma_runtime.c` and `luma_runtime.h`, but they are not two linked runtime libraries inside the Phase 22 branch. They are divergent branch snapshots. Phase 13's header declares `LUMA_RUNTIME_ABI_VERSION 1` and has no `LumaPluginAPI`, `LUMA_FUNCTION`, function object constructor or VM. Phase 22's header declares ABI v2 and adds those facilities. Phase 22's CMake target builds `luma_runtime.c` and `luma_vm.c` as one static library. Its compiler currently links those same sources directly into generated executables.

The Phase 13 runtime is therefore useful as historical design/test evidence, but is not a second dependency to link into Phase 23. ABI v1 host integrations must be recompiled/migrated against ABI v2; binary compatibility is not promised.

## Authoritative ownership boundaries

- `luma_runtime.c/.h`: tagged values, heap objects, allocation, mark/sweep, roots, collection primitives, native/plugin call dispatch, runtime errors and lifecycle.
- `luma_vm.c/.h`: bytecode verification/execution, operand stack, frames, lexical environments and source-line diagnostics. It must use the runtime public API rather than inspect heap internals.
- Native standard library: separately compiled builtin modules registering ordinary `LUMA_NATIVE` values into the VM global environment. Builtins must not depend on private VM frame structures.
- Python interpreter and `module_system.py`: semantic reference for interpreter behavior and project/package module resolution. They remain the compatibility frontend until native module compilation is explicitly implemented.
- Compiler/IR: responsible for rejecting unsupported native constructs before producing an executable. It must not pretend interpreter-only module or standard-library features work natively.

## ABI and migration policy

1. Keep `LUMA_RUNTIME_ABI_VERSION 2` and `LUMA_PLUGIN_API_VERSION 1` for this staged migration.
2. Do not reuse the plugin ABI as the builtin ABI. Builtins are trusted runtime-provided callbacks; plugins are host-provided callbacks subject to host capability policy.
3. Preserve the existing `LumaNativeFn(LumaRuntime *, const LumaValue *, size_t)` callback signature.
4. Every builtin validates its own arity and types, sets a stable runtime error on failure, and returns `luma_nil()` on failure.
5. `luma_call` owns temporary argument roots for the duration of a callback. Builtins may still root local copies of values that must survive beyond the callback or across allocations.
6. New public runtime APIs must be additive and documented. No private `LumaRuntime`, `LumaObject`, or VM frame layout is exposed.
7. Phase 13 remains open/unmerged until the branch history and tests have been reconciled. This phase does not discard or rewrite its commits.

## Native module/import boundary

The interpreter's `ModuleLoader` resolves standard modules, project files and installed package source; caches initialized modules; tracks the active loading stack to detect cycles; and exposes only explicit exports. The native compiler currently has no module-linking/initialization model. Native module support is therefore **not implemented** by this phase's runtime work. The safe current boundary is to reject imports in native compilation with a clear diagnostic. A future module phase must compile the resolved dependency graph, preserve exports/namespaces, initialize each module once in deterministic dependency order, and report cycles before emitting executable code.

## Phase 22 readiness gate

Phase 22 is not yet a fully validated predecessor. Its PR body reports the verifier/fuzz commits after the last complete Linux/Windows run. At the Phase 23 inspection:
- PR workflow run 48804001148: Linux Python 3.11/3.12 and Windows Python 3.11/3.12 passed all listed steps, including native C runtime build/tests and compiler/native compatibility; macOS 3.11/3.12 were cancelled.
- The Phase 23 head's latest quality run 48812151780 passed Linux Python 3.11/3.12, Windows Python 3.11/3.12, VS Code checks and Ubuntu ASan/UBSan; both macOS jobs were cancelled. The separate full-project run 48812151911 passed.
- Therefore macOS remains unverified on the latest Phase 23 head. Keep this platform gate explicit; cancelled jobs are not passes.

## Staged acceptance gates

- Stage A: architecture/ABI audit and authoritative runtime decision (this document).
- Stage B: public native builtin registration contract and a small parity-tested core builtin set.
- Stage C: expand strings/collections/math only where interpreter semantics and public runtime APIs support exact behavior.
- Stage D: module graph compilation/linking, only after the resolver contract and initialization semantics are specified.
- Stage E: memory/sanitizer/platform audit and full CI. Passing tests are evidence, not proof of memory safety.

## Current limitations

- Native standard-library coverage is narrower than the Python interpreter.
- Native module imports and module initialization are not supported.
- The Phase 13 ABI v1 branch is not merged into the Phase 22 chain.
- Plugin callbacks execute in the host process; capability checks are cooperative host policy, not an OS sandbox.
- The VM verifier performs structural opcode/operand/stack-flow checks; it is not a value-type verifier.
- Full Linux/Windows/macOS validation is not yet established for the latest Phase 22/23 chain because the latest macOS matrix jobs were cancelled.

## Phase 23 implementation snapshot

### Stage A — architecture and ABI audit

Completed. The branch records the branch graph, ABI v1/v2 comparison, ownership boundaries, the ABI migration policy and the Phase 22 readiness blocker. No Phase 13 commits were overwritten or merged.

### Stage B — native core builtin layer

Implemented in this branch:

- `native/runtime/luma_stdlib.h/.c` expose `luma_stdlib_install(runtime, globals)` and register core builtins as ordinary native function values.
- Builtins currently installed: `type`, `length`, `number`, `range`, `clock`, and `input`.
- Each callback validates its own arity and input types. Failure sets the runtime error and returns nil; `luma_call` propagates the failure and roots callback arguments.
- `range` validates safe integral numeric arguments, rejects a zero step and caps materialized results at 1,000,000 values. The native number representation is a double, so range arguments are restricted to the exact safe-integer interval.
- The runtime now checks size arithmetic for managed objects, list/map growth, root-stack capacity, native-call argument arrays and GC thresholds. A public byte-length accessor lets numeric conversion reject embedded-NUL strings. Regression tests cover oversized string/call requests and embedded-NUL numeric input.
- The VM installs these builtins into its globals before executing bytecode. The compiler links the builtin source in both debug and release modes; CMake and wheel data files include the same source/header.
- `say expression` remains a VM output instruction, not a registered callable builtin. The callable interpreter form `say(...)`, `text`, `random`, and `std.*` modules are not implemented natively yet.

C and compiler tests were added for builtin registration/calls, type/length/number/range/clock, native input prompt behavior, and interpreter/native output parity for the supported sample. The documented `examples/native-builtins.luma` sample is also built and executed by compiler tests. The current PR quality run 48811546194 passed Linux Python 3.11/3.12 and Windows Python 3.11/3.12, including native CMake/CTest, compiler parity, formatter/linter, docs and package/plugin checks. The Ubuntu ASan/UBSan and VS Code checks also passed. macOS Python 3.11/3.12 remain queued and are not verified. The full-project push and PR workflows 48811538390 and 48811546222 passed their complete test suites. These are CI results; no local execution is claimed.

### Build and test commands

```bash
cmake -S native/runtime -B build/native-runtime
cmake --build build/native-runtime --config Release
ctest --test-dir build/native-runtime -C Release --output-on-failure
```

The CI workflow also runs LUMA formatter/linter checks, VS Code extension JavaScript/JSON validation, and an Ubuntu AddressSanitizer + UndefinedBehaviorSanitizer job. These checks passed in run 48811546194.

### Remaining Phase 23 scope

- Expand the builtin set only where exact interpreter semantics can be preserved; collection/string formatting, object key enumeration and collection mutation APIs still need a deliberate public design.
- Native module imports are not implemented. The current native compiler rejects imports; no module initialization order or module cache is claimed for native executables.
- Full native runtime memory audit, sanitizer results, and Linux/Windows/macOS CI verification remain pending.
