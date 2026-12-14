# std.random

Import with `import std.random`. The module owns a random generator for the current interpreter standard-library instance.

| Function | Arguments | Description |
|---|---|---|
| `seed(value)` | 1 | Seed the module's generator; returns nil |
| `number()` | 0 | Floating-point value in [0, 1) |
| `integer(min, max)` | 2 | Random integer including both endpoints |
| `choice(items)` | 1 | Select one item from a non-empty sequence |
| `shuffle(items)` | 1 | Return a shuffled copy; input list is not shuffled in place |

```luma
import std.random
std.random.seed(123)
say std.random.integer(1, 6)
say std.random.choice(["red", "green", "blue"])
```

A fixed seed makes the sequence reproducible for a given runtime implementation. This module is not a cryptographic random-number generator and must not be used for passwords, tokens or security keys.
