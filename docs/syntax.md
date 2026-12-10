# LUMA syntax reference

LUMA source files use the `.luma` extension. Statements are separated by newlines; indentation is for readability. Blocks end with `end`. Comments begin with `#`.

```luma
constant PI = 3.14159
let name = "LUMA"
set name = "LUMA language"
say "Hello, {name}!"

if PI > 3
    say "large"
otherwise if PI == 3
    say "exactly three"
otherwise
    say "small"
end

function greet(person, greeting = "Hello")
    return "{greeting}, {person}!"
end
say greet("World")
```

## Expressions

Numbers, strings, `true`, `false`, and `nil` are literals. Lists use `[item, ...]`; objects use `{name: value, "other-key": value}`. Calls use parentheses. Properties use `.name`; indexes use `[expression]`.

Precedence from low to high: `or`, `and`, equality, comparisons, `+ -`, `* / %`, `**`. Power is right-associative. Parentheses override precedence. Unary `not` and `-` bind tightly.

## Assignment

Use `set name = value` for reassignment. Compound operators are `+=`, `-=`, `*=`, `/=`, and `**=`. Phase 1's `name = value` form remains accepted. Object properties and list/object indexes can be assigned with `set`.

## Control flow

`if` supports repeated `otherwise if` branches and an optional final `otherwise`. `repeat count times` runs a fixed number of times. `while condition` repeats while its condition is truthy. `break` exits the nearest loop and `continue` advances it. Both are valid only inside loops.

## Strings

Single- and double-quoted strings support `\\n`, `\\t`, `\\r`, `\\0`, and escaped characters. Triple-quoted strings may span lines. `{name}` and `{object.property}` interpolate values.
