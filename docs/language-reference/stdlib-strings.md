# std.strings

Import with `import std.strings`.

| Function | Arguments | Description |
|---|---|---|
| `uppercase(text)` | 1 | Uppercase copy |
| `lowercase(text)` | 1 | Lowercase copy |
| `trim(text)` | 1 | Remove leading/trailing whitespace |
| `split(text, separator)` | 1 or 2 | Split into a list; omitted separator uses host string whitespace splitting |
| `join(separator, items)` | 2 | Convert each item to text and join |
| `replace(text, old, new)` | 3 | Replace occurrences |
| `contains(text, part)` | 2 | Test substring membership |
| `starts_with(text, prefix)` | 2 | Test prefix |
| `ends_with(text, suffix)` | 2 | Test suffix |
| `substring(text, start, end)` | 2 or 3 | Slice using zero-based start and optional exclusive end |

These functions use the host language's string behavior. Index offsets and slicing follow Python Unicode string indexing (code points), not UTF-8 byte offsets.

```luma
import std.strings
let parts = std.strings.split("red,green,blue", ",")
say std.strings.join(" / ", parts)
say std.strings.replace("Luma Lang", "Lang", "Language")
```
