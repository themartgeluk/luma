# Advanced language features — Phase 14

Phase 14 begins the transition from LUMA's dynamic-only type model toward explicit contracts while preserving the original syntax.

## Available now

- Optional annotations on `let` and `constant` declarations.
- Optional parameter annotations and function return annotations.
- Primitive names: `Number`, `Text`, `Boolean`, `Nil`, `Object`, `List<T>`, `Function`, and `Any`.
- Optional types (`T?`) and unions (`A | B`).
- Conservative inference for literals, lists, objects, unary expressions and binary expressions.
- Source-located type diagnostics for initializers, assignments, function arguments, defaults and explicit returns.
- Named arguments for user-defined functions, with duplicate, unknown and missing parameter checks.
- Compile-time type aliases and generic functions with inferred type parameters, including nested forms such as `List<T>`.
- Type checking before CLI run, check and native build.

See [the type reference](types.md) for syntax and current boundaries.

Additional references: [structs and enums](structs-and-enums.md), [pattern matching](pattern-matching.md), [interfaces](interfaces.md), [functional programming](functional-programming.md), [structured error handling](error-handling.md), and [async design](async-design.md). Functional programming and async remain design notes; basic structured error handling is implemented in the interpreter.

## Structured values available in this increment

Structs and simple enums are executable in the interpreter. Structs declare typed fields and are constructed with named or positional values. Enum variants are payload-free singleton values and can be compared for equality. Field reads and writes are supported. Struct methods can use implicit `self`, typed parameters, defaults and return annotations. Explicit interface conformance is also supported. Visibility modifiers and associated enum data are not included yet.

```luma
struct User
    name: Text
    age: Number
end

enum Status
    waiting
    running
    completed
end

let user = User(name = "Mart", age = 16)
let state = Status.running
say user.name
say state
```

## Pattern matching available in this increment

`match` statements support literal patterns, qualified enum variants, wildcard `_`, and an optional `otherwise` block. Enum matches without a wildcard or fallback must cover every declared variant.

```luma
enum Status
    waiting
    running
    completed
end

let current = Status.running
match current
    case Status.waiting
        say "Waiting..."
    case Status.running
        say "Running..."
    case Status.completed
        say "Finished!"
end
```

Type checking rejects unknown variants, incompatible pattern types, duplicate enum cases, and non-exhaustive enum matches. Destructuring, type patterns, optional-value patterns and match expressions are not implemented yet. The native compiler rejects match statements explicitly.

## Why this is incremental

The current interpreter stores ordinary Python values and the compiler lowers the existing AST to a limited scalar IR. This phase deliberately introduces contracts at the shared AST/frontend boundary first. It does not change runtime value representation or claim that all types have a native layout.

The Phase 13 C runtime is still an experimental standalone library. It is not linked to the compiler or interpreter, so this phase does not depend on its object ABI.

## Planned language evolution

1. **Type contracts:** expand inference, generic constraints, function types and flow-sensitive narrowing.
2. **Structured values:** design structs and enums together with constructor, equality, field-layout and serialization semantics.
3. **Behavior contracts:** add interfaces/traits after method dispatch and structural compatibility are specified.
4. **Pattern matching:** define patterns and exhaustiveness rules over the actual enum/optional model.
5. **Error model:** introduce typed errors and propagation after error ownership and stack traces are specified.
6. **Async model:** define tasks, cancellation, scheduling and I/O integration before enabling `async`/ `await`.
7. **Native parity:** lower each accepted feature through the shared IR into the native runtime, with interpreter/native conformance tests.

## Not implemented yet

Interfaces, associated enum data, match expressions, generic structs and constraints, function types, visibility modifiers, closures as first-class values, map/filter/reduce, custom error types, typed catch clauses and asynchronous execution are not implemented by this increment. Basic `try/catch/finally/throw` handling is available in the interpreter. Their keywords/AST placeholders, where present, are not evidence of executable language support.

Do not use the presence of a reserved token or AST node as a feature check. The parser, checker, interpreter, compiler and tests must all support a feature before it is considered implemented.
