# Advanced language features — Phase 25

Phase 25 reconciles the Phase 14 language features with the later Phase 15–24 compiler, package, plugin and ABI v2 runtime line. The implementation is interpreter-first: the static checker and interpreter support a broader language subset than the native compiler.

## Implemented in the interpreter

- Optional variable, constant, parameter and return annotations.
- Primitive, optional, union and generic collection annotations.
- Conservative expression inference and source-located type diagnostics.
- Compile-time type aliases and generic functions with inferred type parameters.
- Named arguments for user-defined functions and struct methods.
- Structs with typed fields, named/positional construction, field access/mutation and methods with implicit `self`.
- Payload-free enums and qualified enum variants.
- Explicit interfaces with exact method-signature conformance checks.
- `match` with literal patterns, enum variants, wildcard `_`, optional `otherwise` and enum exhaustiveness checks.
- `try`, `catch`, `finally` and `throw`, including catching runtime errors and running finalizers during propagation.

The CLI runs the static checker before `luma run`, `luma check` and `luma build`. Unannotated legacy functions remain dynamically checked at runtime; explicit type contracts receive static argument and return checks.

## Native compiler boundary

The ABI v2 native VM supports ordinary functions/closures, collections and its documented core built-ins. It does **not** yet compile generic functions, structs, enums, match, try/catch/throw or named calls. The compiler rejects those constructs with explicit diagnostics rather than generating incorrect bytecode. Type aliases and interfaces are compile-time declarations and are erased.

Native module imports are not yet supported. Interpreter module loading does not imply native module linking or initialization.

## Deliberately not implemented

- Generic structs, generic aliases, constraints/bounds and explicit generic type arguments.
- Associated-data enum variants.
- Destructuring, nested patterns, guards, type patterns and match expressions.
- Runtime interface objects, inheritance, dynamic interface dispatch or variance.
- Custom error classes, typed catch clauses, rethrow syntax and structured stack traces.
- Async/await, task values, schedulers and asynchronous I/O.
- Higher-order collection APIs such as map/filter/reduce and anonymous-function syntax.

## Runtime architecture

The Phase 13 ABI v1 runtime remains separate historical work. The Phase 22 ABI v2 runtime and VM are authoritative for the current native compiler. Phase 25 does not introduce a second runtime library, collector or plugin ABI.

See [types](types.md), [structs and enums](structs-and-enums.md), [interfaces](interfaces.md), [pattern matching](pattern-matching.md), [error handling](error-handling.md), [native backend compatibility](compiler/native-backend.md), and the [Phase 25 reconciliation record](phase25-language-feature-reconciliation.md).
