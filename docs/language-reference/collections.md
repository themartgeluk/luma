# Collections and objects

The current language front end has two literal collection forms: lists and objects.

## Lists

Lists use square brackets and comma-separated expressions:

```luma
let empty = []
let numbers = [2, 4, 6]
say numbers[0]
say length(numbers)
```

Indexes are zero-based. The current interpreter uses host-list semantics for indexing and mutation. An invalid index produces a runtime error. List literals may span lines and may include a trailing comma.

```luma
let values = [
    10,
    20,
    30,
]
set values[1] = 99
set values[0] += 1
```

## Objects

Objects use braces with name or string keys and colon-separated values:

```luma
let user = {
    name: "Ada",
    age: 36,
    "display-name": "Ada Lovelace",
}
say user.name
say user["display-name"]
```

Dot access requires an identifier-shaped property name. Bracket access can use a computed key. The interpreter represents ordinary objects as key/value maps.

## Mutation

A variable binding and the object it refers to are different things. Reassign a binding with `set name = value`; update an element or property with an assignment target:

```luma
let user = {name: "Ada", age: 36}
set user.age = 37
set user["name"] = "Grace"
```

Compound assignment is available for assignable variables, properties and indexes where the runtime operation is valid.

## Length

The global `length(value)` accepts strings, lists and objects. It returns the number of characters/items/keys according to the host value's length behavior. Other types cause a type error.

## Collection helper modules

`std.collections` and its alias `std.lists` provide callback-oriented helpers in the interpreter:

| Function | Call form | Result |
|---|---|---|
| `map` | `map(list, function)` | new list of callback results |
| `filter` | `filter(list, function)` | items whose callback result is truthy |
| `reduce` | `reduce(list, function, initial)` | accumulated value |
| `sort` | `sort(list)` | sorted list |
| `reverse` | `reverse(list)` | reversed copy |
| `find` | `find(list, function)` | first matching item or `nil` |
| `any` | `any(list, function)` | whether any callback result is truthy |
| `all` | `all(list, function)` | whether every callback result is truthy |
| `contains` | `contains(list, value)` | membership Boolean |

Callbacks are LUMA functions. The helper module invokes them through the interpreter, preserving lexical closures.

```luma
import std.collections

function is_even(value: Number) -> Boolean
    return value % 2 == 0
end

let values = [1, 2, 3, 4]
let evens = std.collections.filter(values, is_even)
say evens
```

These standard-library modules are interpreter-hosted and are not available through native module imports at present.
