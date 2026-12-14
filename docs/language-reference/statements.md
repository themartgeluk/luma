# Statements and control flow

A statement occupies a line or a compound block. Newlines separate statements. Compound blocks terminate with `end`.

## Output

The `say` statement evaluates one expression and sends its display form to the interpreter output callback:

```luma
say "Hello"
say 2 + 2
```

The global callable `say(...)` is also available in the interpreter and prints multiple values separated by spaces. The statement and callable are distinct syntax/runtime paths; native VM support is narrower.

## Conditional statements

```luma
if score >= 90
    say "Excellent"
otherwise if score >= 60
    say "Passed"
otherwise
    say "Try again"
end
```

An `if` statement has one initial condition, zero or more `otherwise if` branches, and an optional final `otherwise`. The first truthy branch executes. If none match, the `otherwise` body executes when present.

## Fixed-count loops

```luma
repeat 5 times
    say "Repeated"
end
```

The count must evaluate to an integer, not a Boolean, and must be between zero and the interpreter's one-million-iteration limit. A negative, fractional or excessively large count is rejected.

## While loops

```luma
let count = 0
while count < 3
    say count
    set count += 1
end
```

The condition is evaluated before each iteration. Ensure that loop state changes so the condition can eventually become false.

## break and continue

```luma
repeat 10 times
    if counter == 5
        break
    end
end
```

`break` exits the nearest enclosing loop. `continue` skips the remainder of the current iteration and proceeds to the next iteration. Both are valid only inside loops.

## Functions and return

`return` exits the current function. It may include an expression; without one, the function returns `nil`.

```luma
function classify(value)
    if value > 0
        return "positive"
    end
    return "zero or negative"
end
```

Using `return` outside a function is a runtime error.

## Match statements

```luma
match status
case Status.waiting
    say "Waiting"
case Status.running
    say "Running"
otherwise
    say "Finished or failed"
end
```

Cases are checked in order. The first equal value is selected. The identifier `_` is treated as a wildcard. An optional `otherwise` runs when no case matches. Current matching is value/literal/enum-oriented; it is not a general destructuring-pattern system.

## Statement boundaries

A newline is required between ordinary statements. Multiple statements separated only by spaces are not accepted. A block can contain nested blocks and declarations. The parser reports a missing `end` when a compound block reaches end-of-file before closing.
