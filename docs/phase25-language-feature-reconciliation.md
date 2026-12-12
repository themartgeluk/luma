# Phase 25 — Language feature reconciliation

Status: integration branch created from the Phase 24 installer/distribution head. No Phase 14 implementation has been copied into this branch yet. This document records the compatibility boundary and the staged acceptance gates before code is ported.

## Branch provenance

- Base branch: `phase-24-installer-distribution`
- Base commit at branch creation: `23f60f501cb53b9376598ba3a950101411197f24`
- Phase 24 PR: #16 (draft; remains unmerged)
- Phase 23 PR: #15 (draft; remains unmerged)
- Phase 22 PR: #14 (draft; remains unmerged)
- Phase 14 PR: #6 (draft; based on Phase 13, not an ancestor of Phase 24)

This branch deliberately starts from Phase 24, so all later package, plugin, native runtime/VM, standard-library and installer work remains in its ancestry. It is not a merge of Phase 14's Phase 13-based branch.

## Why reconciliation is required

Phase 14's branch is based on `phase-13-native-core`; Phase 15 starts separately from `main`, and Phase 18–24 descend from the Phase 15/16/17 chain. Phase 14's code therefore is not present merely because Phase 24's PR is later in the phase numbering.

The two branches edit overlapping language-front-end files. The Phase 14 PR changes:

- `src/luma/ast_nodes.py`
- `src/luma/lexer.py`
- `src/luma/tokens.py`
- `src/luma/parser.py`
- `src/luma/interpreter.py`
- `src/luma/compiler.py`
- `src/luma/ir.py`
- `src/luma/runtime.py`
- `src/luma/cli.py`
- `src/luma/errors.py`

Phase 24 already has all ten files, with independently evolved implementations. Phase 24 does **not** contain the Phase 14-only `src/luma/type_checker.py`, `tests/test_advanced_types.py`, or `tests/test_advanced_data_types.py`. Those are feature candidates, not files that can simply be assumed to work against the later parser/interpreter.

## Feature inventory from Phase 14

Phase 14 documents the following interpreter-side features:

1. Optional annotations on variable and constant declarations.
2. Parameter and return annotations.
3. Primitive, optional, union and generic collection types.
4. Conservative inference and source-located type diagnostics.
5. Named arguments for user-defined functions.
6. Compile-time aliases and generic functions.
7. Struct declarations, construction, fields, mutation and methods.
8. Payload-free enum declarations and qualified variants.
9. A supported subset of `match`, including enum exhaustiveness checks.
10. Interfaces with explicit method conformance.
11. `try`, `catch`, `finally` and `throw` in the interpreter.

Phase 14 explicitly documents async/await and higher-order functional APIs as design-only, not implemented. These must not be presented as working language features.

## Native compiler compatibility boundary

Phase 14 explicitly rejects native compilation for structs, enums, match and structured exception handling. The Phase 22/23 native compiler and VM were developed separately and do not acquire these constructs automatically.

The first integration target is interpreter and CLI correctness. Native compilation must remain fail-closed for unsupported constructs with a source-located diagnostic. Do not silently erase annotations or lower unsupported AST nodes into incorrect bytecode. Native support for any construct requires a separately designed IR/bytecode representation and interpreter/native parity tests.

## Integration strategy

### Stage A — compatibility inventory

- Keep this branch based on Phase 24.
- Compare each Phase 14 front-end change against the Phase 24 implementation.
- Identify AST fields, token kinds, parser productions and interpreter dispatch changes that can be ported independently.
- Record every intentional incompatibility and keep native compilation fail-closed.
- Preserve Phase 24's CLI, module resolver, compiler, runtime and package/installer integration.

### Stage B — static type contracts

- Port the Phase 14 type-checker as a separately reviewed module.
- Adapt it to the current AST and current CLI/module-loading flow rather than copying the old CLI wholesale.
- Add annotated declarations, typed function signatures, optional/union/generic annotations and named arguments in small slices.
- Run the existing full interpreter, package, plugin, compiler and native-runtime suites after each slice.

### Stage C — structured interpreter values

- Port structs and enums without replacing current runtime objects or native ABI types.
- Specify property lookup, method binding, mutation and equality semantics against the current interpreter.
- Keep the static checker and runtime checks aligned.
- Add focused regression tests for invalid constructors, unknown fields, duplicate values and method receiver behavior.

### Stage D — control-flow constructs

- Port match and structured exception handling independently.
- Verify loop/function control-flow signals are not accidentally swallowed by `finally`.
- Ensure catch bindings are scoped and cleanup runs exactly once.
- Reject unsupported constructs in native compilation until a correct lowering exists.

### Stage E — release/readiness gate

- Run all Python tests and lint/format checks.
- Run Linux, Windows and macOS matrices on Python 3.11 and 3.12.
- Run native CMake/CTest and ASan/UBSan.
- Run compiler parity and fail-closed tests for every unsupported advanced construct.
- Rebuild Windows EXE, macOS and Linux packages from this integrated branch and validate install/repair/upgrade/uninstall.
- Keep PR draft until all required checks pass and documented feature boundaries match actual behavior.

## Non-goals for this phase

- No ABI v1 runtime merge from Phase 13.
- No second runtime library or duplicate garbage collector.
- No automatic claim of native support for interpreter-only constructs.
- No async scheduler, task values, `async`/`await`, or speculative functional APIs.
- No public release or installer signing changes unless a separate release phase explicitly addresses them.

## Initial acceptance checklist

- [x] Branch created from Phase 24.
- [x] Phase 14/Phase 15–24 ancestry difference documented.
- [x] Overlapping files and missing Phase 14-only modules identified.
- [x] Initial AST/parser compatibility map completed; the Phase 14 AST, lexer, tokens and parser are now on this branch.
- [x] Phase 14 type-checker module ported and wired into CLI run/check/build and direct native compilation.
- [x] Named arguments, structs, enums, struct methods, interfaces, match and structured exception handling are integrated in the interpreter.
- [x] Native compiler has explicit fail-closed boundaries for structs, enums, match, try/catch/throw, named arguments and generic functions; type aliases and interfaces are erased as compile-time declarations.
- [ ] Advanced Phase 14 regression suites pass with the existing full suite (CI pending).
- [ ] All supported OS/Python CI cells pass on the final Phase 25 head.
- [ ] Installer packages rebuilt and lifecycle-tested from the integrated head.

## Current implementation snapshot

The Phase 14 front end and static checker have been ported onto the Phase 24 branch without replacing the Phase 24 compiler/IR/native VM or plugin-aware interpreter initialization. The current interpreter now handles:

- Typed declarations and function signatures as static contracts.
- Named arguments for user functions and struct methods.
- Type aliases and interfaces as compile-time declarations.
- Struct and payload-free enum values, constructors, field access/mutation, methods and enum equality.
- Explicit interface conformance validation.
- Literal/enum/wildcard match cases and enum exhaustiveness checks.
- try/catch/finally/throw, including catching LUMA runtime errors and running finalizers during normal completion or exception propagation.

The static checker is conservative and does not add runtime type enforcement. Native compilation remains intentionally narrower: structs, enums, match and structured exception handling are rejected; named calls and generic functions are rejected; static type aliases and interface declarations are erased.

The full Phase 14 test files tests/test_advanced_types.py and tests/test_advanced_data_types.py have been restored to the branch, plus Phase 25 native-boundary tests. Passing status is not claimed until GitHub Actions finishes.
