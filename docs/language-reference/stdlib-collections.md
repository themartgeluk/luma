# std.collections and std.lists

Both module names expose the same functions. They accept lists and LUMA callback functions.

| Function | Arguments | Description |
|---|---|---|
| `map(items, callback)` | 2 | New list containing callback(item) for every item |
| `filter(items, callback)` | 2 | New list containing items for which callback(item) is truthy |
| `reduce(items, callback, initial)` | 3 | Fold items left-to-right; callback(accumulator, item) |
| `sort(items)` | 1 | Sorted copy |
| `reverse(items)` | 1 | Reversed copy |
| `find(items, callback)` | 2 | First item with truthy callback result, or nil |
| `any(items, callback)` | 2 | True if any callback result is truthy |
| `all(items, callback)` | 2 | True if every callback result is truthy |
| `contains(items, value)` | 2 | Membership test |

Callbacks execute through the LUMA interpreter and can access captured lexical variables. The helpers return new lists; they do not mutate the input list. `sort` uses host ordering and can fail for mutually incomparable values.

```luma
import std.collections
function is_long(word: Text) -> Boolean
    return length(word) > 4
end
let words = ["cat", "tiger", "owl", "rabbit"]
let long_words = std.collections.filter(words, is_long)
let upper_words = std.collections.map(long_words, uppercase_word)
```

In this example, define `uppercase_word` as a LUMA function before calling `map`; callbacks are ordinary user functions.
