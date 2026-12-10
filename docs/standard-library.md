# Standard library

The standard library is built into the runtime and requires no installation.

- `std.math`: abs, round, floor, ceil, sqrt, power, min, max, clamp, sin, cos, tan, log, PI, E.
- `std.strings`: uppercase, lowercase, trim, split, join, replace, contains, starts_with, ends_with, substring.
- `std.json`: stringify, parse.
- `std.files`: read, write, append, exists, delete, mkdir, list.
- `std.dates`: now, today, timestamp, format, parse, add_days.
- `std.random`: seed, number, integer, choice, shuffle.
- `std.system`: cwd, os, platform, env, args, version.
- `std.collections` and `std.lists`: map, filter, reduce, sort, reverse, find, any, all, contains.

```luma
import std.math
import std.json
say std.math.sqrt(144)
let record = {name: "Alex", score: 42}
let encoded = std.json.stringify(record)
say std.json.parse(encoded).name
```

Trigonometric functions use radians. Random seeding affects the LUMA standard-library random module. Date timestamps are Unix seconds; formatting/parsing use Python strftime/strptime patterns. Collection callbacks accept LUMA functions and preserve their lexical closures.
