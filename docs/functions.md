# Functions and built-ins

Functions are declared with `function`, have lexical scope, and return values with `return`.

```luma
function greet(name, greeting = "Hello")
    let message = "{greeting}, {name}!"
    return message
end

say greet("World")
say greet("LUMA", "Welcome")
```

Parameters are required unless they have a default expression. Required parameters must come before optional ones. Functions support recursion, nested declarations, and local variables. A function without `return` returns `nil`.

## Built-ins

- `say(value, ...)`: print values separated by spaces.
- `input(prompt?)`: read a line; optional prompt defaults to empty text.
- `length(value)`: length of a string, list, or object.
- `type(value)`: returns `number`, `string`, `boolean`, `null`, `list`, `object`, or `function`.
- `number(value)`: convert a numeric string or number to a number.
- `text(value)`: convert a value to display text.
- `random()`, `random(max)`, `random(min, max)`: random floating-point or bounded numeric value.
- `range(stop)`, `range(start, stop)`, `range(start, stop, step)`: create an integer list.
- `clock()`: current Unix time in seconds.

## Native backend compatibility

The standalone native VM currently supports `type`, `length`, `number`, `range`, `clock`, and `input` as native core builtins. The `say expression` statement is supported as VM output. The callable `say(...)` form, `text`, and `random` are not yet installed in the native VM. Default parameters are also unsupported by native compilation. See [native backend compatibility](compiler/native-backend.md).
