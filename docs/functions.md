# Functions and built-ins

Functions are declared with `function`, have lexical scope, and return values with `return`.

```luma
function greet(name: Text, greeting: Text = "Hello") -> Text
    let message = "{greeting}, {name}!"
    return message
end

say greet("World")
say greet(name = "LUMA", greeting = "Welcome")
```

Parameters are required unless they have a default expression. Required parameters must come before optional ones. Functions support recursion, nested declarations, local variables, optional type annotations and return annotations. A function without `return` returns `nil`.

Named arguments are available for user-defined LUMA functions. Positional arguments must come before named arguments. A parameter cannot be supplied twice, and unknown or missing parameter names are reported. Built-in and native functions currently accept positional arguments only. Struct methods accept positional and named arguments.

The optional static checker validates annotated parameter and return contracts before CLI execution or native build. See [the type reference](types.md).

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
