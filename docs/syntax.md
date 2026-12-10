# Syntax reference

Statements end at a newline. Blocks end with `end`.

```luma
let score = 10
score = score + 5
say "Score: {score}"

if score > 10
    say "High"
otherwise
    say "Low"
end

function double(value)
    return value * 2
end

repeat 3 times
    say "Again"
end
```

Comments begin with `#`. Strings support common backslash escapes. Expressions support arithmetic, comparisons, equality, `and`, `or`, and `not`.
