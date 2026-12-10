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
- Generic syntax is currently supported for collection annotations such as `List<Number>`; generic function/struct declarations and type-parameter inference are not implemented.
- Function types, aliases, generic user-defined structs, interfaces/traits and exhaustive pattern matching are not implemented yet. Basic non-generic structs and payload-free enums are implemented in the interpreter.
- Property access and imported/dynamic values conservatively infer as `Any`.
- Async/await tokens are reserved groundwork only; no asynchronous scheduler or task runtime exists.
- The native C backend still supports only its previously documented scalar IR subset. It does not compile user functions, collections, named calls or advanced declarations.
- Phase 13's C runtime remains a separate experimental library and is not used by this checker or by the compiler pipeline.

This phase builds the first enforceable type-contract layer without changing the existing runtime representation or pretending the advanced type system is complete.
