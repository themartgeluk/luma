# Expressions and operators

Expressions produce values. They can appear in declarations, assignments, conditions, function arguments, returns, collection values and output statements.

## Primary expressions

The parser supports:

- number, string, boolean and null literals;
- identifiers;
- parenthesized expressions;
- list literals: `[value, value]`;
- object literals: `{name: value, "other-key": value}`.

```luma
let empty = []
let scores = [10, 20, 30]
let person = {name: "Ada", age: 36, "display-name": "Ada Lovelace"}
let value = (scores[0] + scores[1]) * 2
```

Object keys must be identifiers or quoted strings. Values are arbitrary expressions. A trailing comma is accepted in list and object literals.

## Property access, indexing and calls

```luma
let person = {name: "Ada", age: 36}
say person.name
say person["name"]
say person.age

function double(n)
    return n * 2
end
say double(21)
```

Property access uses a dot followed by an identifier. Indexing uses square brackets and an expression. Calls use parentheses. These operations can be chained, for example `records[0].name` or `module.function(value)`.

The runtime determines which properties and indexes are valid. Invalid lookups produce runtime errors. The static checker conservatively treats many property and imported values as `Any`.

## String interpolation

A string containing `{` is parsed as an interpolated expression. The interpreter replaces simple dotted variable paths inside braces.

```luma
let name = "Ada"
let user = {name: "Grace"}
say "Hello, {name}"
say "Hello, {user.name}"
```

Interpolation supports a variable name or a dotted property path. It is not a general nested expression language: do not assume that arithmetic or function calls inside braces are evaluated. Use concatenation or a separate variable for computed values.

## Unary operators

| Operator | Meaning |
|---|---|
| `-` | numeric negation |
| `not` | logical negation |

```luma
let balance = -12
let enabled = not false
```

## Binary operators and precedence

Operators are evaluated according to the following precedence, from lowest to highest. Operators on the same row share a precedence level.

| Precedence | Operators | Meaning |
|---:|---|---|
| 1 | `or` | logical OR |
| 2 | `and` | logical AND |
| 3 | `== != < <= > >=` | equality and comparisons |
| 4 | `+ -` | addition and subtraction |
| 5 | `* / %` | multiplication, division and remainder |
| 6 | `**` | exponentiation |

Exponentiation is right-associative. Other binary operators at a given precedence level are parsed left-associatively. Parentheses override precedence.

```luma
say 2 + 3 * 4       # 14
say (2 + 3) * 4     # 20
say 2 ** 3 ** 2     # 512
say 10 % 3          # 1
```

## Comparisons and equality

Equality uses `==`; inequality uses `!=`. Numeric ordering uses `<`, `<=`, `>` and `>=`. The interpreter applies the host runtime's supported comparison behavior to values; comparing incompatible value categories may raise a runtime error.

Struct instances and enum values have value-aware equality behavior implemented by their runtime representations. Enum equality compares the enum type and variant.

## Boolean operations and truthiness

The operators `and`, `or` and `not` are available. Conditions use LUMA truthiness. False-like values include `false`, `nil`, numeric zero and empty strings/lists/objects; other values are truthy.

Use explicit comparisons when the intended condition is not simply “has a non-empty value”.
