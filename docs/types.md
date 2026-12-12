# Values, annotations and static checking

LUMA keeps its dynamic value model while adding optional static contracts. Existing unannotated programs remain valid. The CLI's `luma check`, `luma run`, and `luma build` commands validate these contracts before execution or compilation.

## Runtime value types

| LUMA annotation | Runtime category | Examples |
|---|---|---|
| `Number` | number | `12`, `3.5` |
| `Text` | string | `"hello"` |
| `Boolean` | boolean | `true`, `false` |
| `Nil` | null | `nil` |
| `List<T>` | list | `List<Number>` |
| `Object` | object | `{name: "Ada"}` |
| `Function` | function | function values |

`String`, `Bool`, `Null`, and lowercase runtime names are accepted aliases. `Any` (or an omitted annotation) opts out of static guarantees for that value.

## Variable annotations and inference

```luma
let username: Text = "Mart"
let age: Number = 16
let active: Boolean = true
let scores: List<Number> = [80, 95, 72]

# Inferred declarations remain supported.
let greeting = "Hello"
```

The checker infers literal, list, object, unary and binary expression types. It checks the initializer against an explicit annotation and checks later assignments against the declared type.

## Optional and union types

```luma
let nickname: Text? = nil
let identifier: Number | Text = "A-42"
```

`T?` is shorthand for `T | Nil`. Union compatibility is conservative: a value must fit one of the declared alternatives.

## Type aliases

Named aliases reuse an existing type contract:

```luma
type UserId = Number
type DisplayName = Text

let account: UserId = 42
let label: DisplayName = "LUMA"
```

Aliases are compile-time names, not new runtime value types. Recursive aliases are rejected when resolved. Generic aliases are not supported yet.

## Generic functions

Generic functions declare type parameters after the function name. LUMA infers each parameter from call arguments and substitutes it into the return contract:

```luma
function first<T>(items: List<T>) -> T
    return items[0]
end

function identity<T>(value: T) -> T
    return value
end

let score = first([10, 20, 30])
let name = identity("LUMA")
```

Inference currently supports direct type parameters and nested generic containers such as `List<T>`. A type parameter that cannot be inferred from arguments is a type error. This is intentionally a small, predictable generic system; bounds, constraints, generic structs and explicit type arguments are not implemented.

## Function contracts

```luma
function add(a: Number, b: Number) -> Number
    return a + b
end

function greet(name: Text, greeting: Text = "Hello") -> Text
    return "{greeting}, {name}!"
end

say add(2, 3)
say greet(name = "World")
```

Parameter annotations and return annotations are optional. Defaults keep the existing rule that required parameters must come first. Named arguments are supported for user-defined LUMA functions; built-ins continue to use positional arguments.

## Current guarantees and boundaries

The checker runs before CLI execution and native compilation. It reports source-aware errors for annotated variable initializers, assignments, function arguments, defaults and explicit return values. Simple expression inference is available, but this is not yet a full constraint-solving type system.

Current limitations:
- Struct and enum types are supported by the interpreter; their declarations are rejected by the native compiler with an explicit diagnostic.
- Generic functions and inference are supported for direct type parameters and nested generic annotations such as `List<T>`. Generic structs, generic aliases, constraints/bounds and explicit type arguments are not implemented.
- Function values and closures exist in the ABI v2 runtime/VM; explicit callable type signatures, generic structs and richer destructuring patterns are not implemented.
- Explicit interfaces and exact struct-method conformance are supported by the interpreter; there are no runtime interface objects, inheritance or dynamic interface dispatch.
- Property access and imported/dynamic values conservatively infer as `Any`.
- Async/await syntax, task values and a scheduler are not implemented.
- The ABI v2 native VM supports ordinary functions/closures, collections and the documented native built-ins, but does not yet compile generic functions, structs, enums, match, try/catch/throw or named calls. Those constructs are rejected explicitly.
- Type aliases and interfaces are compile-time declarations and are erased during native lowering.
- Native module imports are not yet supported; the compiler rejects them rather than pretending the interpreter module resolver is available natively.
- Phase 13's ABI v1 runtime remains a separate historical branch. The Phase 22 ABI v2 runtime/VM is authoritative for the current native compiler.
- Async/await and higher-order functional APIs remain design-only; no scheduler, task runtime or map/filter/reduce function values are provided by this feature increment.

This phase builds the first enforceable type-contract layer without changing the existing runtime representation or pretending the advanced type system is complete.
