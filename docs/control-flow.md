# Control flow

## Conditions

```luma
if score >= 90
    say "Excellent"
otherwise if score >= 70
    say "Good"
otherwise
    say "Keep practicing"
end
```

Each selected branch executes in its own lexical block scope.

## Repeat

```luma
repeat 3 times
    say "Again"
end
```

The count must be an integer from zero through 1,000,000.

## While

```luma
let score = 0
while score < 100
    set score += 10
end
```

While loops are capped at 1,000,000 iterations as a safety guard. This is a runtime guard, not a time limit.

## Break and continue

`break` exits the nearest loop. `continue` skips to its next iteration. Both must occur inside a loop; a function call starts a fresh loop-control context, so a function cannot break a caller's loop.
