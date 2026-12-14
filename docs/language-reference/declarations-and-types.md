# Declarations and types

LUMA supports dynamic runtime values with optional static type annotations. An annotation is a checked contract; it does not create a new runtime representation for primitive values.

## Variables: let

Use `let` to create a binding:

```luma
let name = "LUMA"
let attempts: Number = 3
let active: Boolean = true
```

A declaration requires an initializer. The name is introduced in the current scope. Redeclaring a name in the same scope is rejected by the static checker/runtime environment.

## Constants

Use `constant` for a read-only binding:

```luma
constant MAX_RETRIES = 5
constant TITLE: Text = "LUMA"
```

A constant cannot be reassigned. The initializer is evaluated when the declaration executes.

## Assignment

Use `set` for explicit reassignment:

```luma
let count = 1
set count = 2
set count += 3
set count -= 1
set count *= 2
set count /= 2
set count **= 2
```

The parser also accepts the compatibility form `name = value` as an assignment statement. Prefer `set` because it is the documented explicit form. Assignment targets may be variables, properties or indexed values.

Compound assignment operators are `+=`, `-=`, `*=`, `/=` and `**=`. There is no `%=` token in the current lexer.

## Built-in type names and aliases

| Canonical type | Accepted aliases |
|---|---|
| `Number` | `number` |
| `Text` | `String`, `string` |
| `Boolean` | `Bool`, `boolean` |
| `Nil` | `Null`, `null`, `Void` |
| `List` | `list` |
| `Object` | `object` |
| `Function` | `function` |
| `Any` | `any` |

Numbers such as `1` and `1.5` share the `Number` type. `Any` opts out of a specific static contract.

## Optional and union types

An optional type uses a question mark:

```luma
let nickname: Text? = nil
```

This is shorthand for a union with null. A union uses a vertical bar:

```luma
let identifier: Number | Text = "A-42"
```

The checker normalizes aliases and validates values against the declared alternatives.

## Generic collection annotations

Generic type syntax uses angle brackets:

```luma
let scores: List<Number> = [10, 20, 30]
let names: List<Text> = ["Ada", "Grace"]
```

The checker understands nested generic annotations for supported collection types. It does not mean the runtime list enforces element types after creation in all dynamic contexts.

## Type aliases

A type alias introduces a compile-time name:

```luma
type UserId = Number
type Label = Text | Nil

let id: UserId = 42
let label: Label = nil
```

Aliases are resolved by the checker and erased during native lowering. Recursive aliases are rejected. Generic aliases are not supported.

## Static checker behavior

The checker validates annotated initializers, assignments, function parameters, defaults and explicit return values. It infers straightforward literal, list, object, unary and binary expression types. It is intentionally conservative: dynamic property access and imported values may be inferred as `Any`.

The checker does not turn LUMA into a fully statically typed runtime. Unannotated values remain dynamically represented. See [feature compatibility](compatibility.md).
