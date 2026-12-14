# std.math

Import with `import std.math`. The module exposes numeric functions and two constants.

| Name | Arguments | Description |
|---|---|---|
| `abs(x)` | 1 | Absolute value |
| `round(x)` | 1 or 2 | Round to nearest integer, optionally to a number of decimal places |
| `floor(x)` | 1 | Greatest integer not greater than x |
| `ceil(x)` | 1 | Smallest integer not less than x |
| `sqrt(x)` | 1 | Square root |
| `power(x, y)` | 2 | x raised to y |
| `min(a, ...)` | 1+ | Smallest supplied value |
| `max(a, ...)` | 1+ | Largest supplied value |
| `clamp(x, low, high)` | 3 | Restrict x to the inclusive low/high interval |
| `sin(x)`, `cos(x)`, `tan(x)` | 1 | Trigonometric functions |
| `log(x)` | 1 | Natural logarithm |
| `log(x, base)` | 2 | Logarithm in the supplied base |
| `PI` | constant | Mathematical π |
| `E` | constant | Mathematical e |

Trigonometric inputs are in radians. Domain errors (for example a square root of a negative real value) are raised by the host math library.

```luma
import std.math
let radius = 4
let area = std.math.PI * std.math.power(radius, 2)
say std.math.round(area, 2)
say std.math.clamp(120, 0, 100)
```
