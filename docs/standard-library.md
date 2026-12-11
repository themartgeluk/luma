# Standard library

The Python interpreter provides the `std.*` modules below without installation. These modules are currently interpreter-only: the native standalone backend does not yet compile module imports or execute these Python-defined module implementations.

The native VM has a separate, deliberately smaller core builtin layer: `type`, `length`, `number`, `range`, `clock`, and `input`. Its exact supported behavior and limits are documented in [the native backend guide](compiler/native-backend.md). Do not assume that a `std.*` module or every interpreter builtin is available in native executables.

- `std.math`: abs, round, floor, ceil, sqrt, power, min, max, clamp, sin, cos, tan, log, PI, E.
- `std.strings`: uppercase, lowercase, trim, split, join, replace, contains, starts_with, ends_with, substring.
- `std.json`: stringify, parse.
- `std.files`: read, write, append, exists, delete, mkdir, list.
- `std.dates`: now, today, timestamp, format, parse, add_days.
- `std.random`: seed, number, integer, choice, shuffle.
- `std.system`: cwd, os, platform, env, args, version.
- `std.collections` and `std.lists`: map, filter, reduce, sort, reverse, find, any, all, contains.
- `std.ai`: OpenAI-compatible assistant, chat, JSON output, streaming callbacks, embeddings, image understanding, cosine similarity.
- `std.data`: CSV tables, filtering with LUMA callbacks, sorting, grouping, sum, average, median and missing-value handling.
- `std.ml`: linear/logistic regression, k-nearest neighbors, decision trees, k-means, a small neural network, train/test split, evaluation and persistence.
- `std.vectors`: persistent SQLite-backed vectors with cosine similarity search.

```luma
import std.math
import std.json
say std.math.sqrt(144)
let record = {name: "Alex", score: 42}
let encoded = std.json.stringify(record)
say std.json.parse(encoded).name
```

Trigonometric functions use radians. Random seeding affects the LUMA standard-library random module. Date timestamps are Unix seconds; formatting/parsing use Python strftime/strptime patterns. Collection callbacks accept LUMA functions and preserve their lexical closures.
