# Values and types

LUMA has six core value categories:

| Type | Examples | Notes |
|---|---|---|
| number | `12`, `3.5` | Integers and floating-point values share one type. |
| string | `"hello"` | Unicode text; supports interpolation and methods. |
| boolean | `true`, `false` | Logical values. |
| null | `nil` (also `null`) | The absence of a value. |
| list | `[1, "two"]` | Ordered, mutable collection; zero-based indexes. |
| object | `{name: "Ada"}` | Mutable string-keyed property collection. |

Use `type(value)` to get a type name and `length(value)` or `.length` for strings and lists. List methods include `add(value)`, `append(value)`, `remove(value)`, `pop()`, `clear()`, and `contains(value)`. String methods include `upper()`, `lower()`, `trim()`, `contains(text)`, and `replace(old, new)`.

`+` adds two numbers, concatenates two strings, or joins two lists. Other arithmetic operators require numbers. Ordering comparisons accept two numbers or two strings. Equality compares values. Conditions use LUMA truthiness: `false`, `nil`, numeric zero, and empty strings/lists/objects are false; other values are true.

Variables are declared with `let`; constants use `constant`. Reassign with `set`. Constants cannot be rebound, although values held inside a mutable list or object remain mutable.
