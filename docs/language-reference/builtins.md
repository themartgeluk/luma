# Global built-in functions

The interpreter installs the following global functions. Calls to built-ins currently use positional arguments; named arguments are supported for user-defined LUMA functions, not for these built-ins.

| Function | Accepted call forms | Behavior |
|---|---|---|
| `say` | `say(value, ...)` | Prints values separated by spaces; returns `nil`. |
| `input` | `input()`, `input(prompt)` | Reads one line; prompt is converted to text. |
| `length` | `length(value)` | Length of a string, list or object. |
| `type` | `type(value)` | Returns a runtime type-name string. |
| `number` | `number(value)` | Converts a value to a number or raises a conversion error. |
| `text` | `text(value)` | Converts a value to display text. |
| `random` | `random()`, `random(max)`, `random(min, max)` | Random numeric value. |
| `range` | `range(stop)`, `range(start, stop)`, `range(start, stop, step)` | Creates an integer list. |
| `clock` | `clock()` | Current Unix timestamp in seconds. |

## Details

### say

The callable form accepts zero or more values and joins their display representations with spaces. The statement form `say expression` is also available.

### input

The optional prompt is converted to text and passed to the configured input function. The result is a string.

### length

Accepts strings, lists and objects. It does not accept numbers, Booleans, functions or structs.

### type

Returns one of `number`, `string`, `boolean`, `null`, `list`, `object` or `function` for common runtime values. Struct instances return their struct name; enum values return their enum name.

### number

Boolean values convert to 1 or 0. Numeric strings are converted to integer or floating-point values depending on whether the string contains a decimal point. Invalid conversions raise an error.

### text

Converts `nil` to the text `nil`, Booleans to `true` or `false`, and lists/objects/structs/enums to their display representation.

### random

- `random()` returns a floating-point value in the range [0, 1).
- `random(max)` requires an integer and returns an integer from zero through max, inclusive.
- `random(min, max)` requires numeric bounds and returns a floating-point value between them.

### range

Arguments must be integers (Booleans are not accepted as integers). The one-, two- and three-argument forms follow Python's range start/stop/step convention. The resulting list is capped at one million elements.

### clock

Returns seconds since the Unix epoch as a number.

## Native VM built-ins

The standalone native VM currently supports a separate smaller core set: `type`, `length`, `number`, `range`, `clock` and `input`. The callable `say(...)`, `text` and `random` are not currently installed in the native VM. The `say expression` output statement is supported there. See [native backend documentation](../compiler/native-backend.md).
