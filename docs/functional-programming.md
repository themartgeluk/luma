# Functional programming — design note

**Status: not implemented.** LUMA currently supports ordinary functions and list values, but functions are not yet first-class closures.

The intended functional layer should build on predictable transformations rather than introduce a second collection model.

Proposed standard operations:

    # Future API sketch — not executable yet:
    let doubled = values.map(function(value)
        return value * 2
    end)

    let positives = values.filter(function(value)
        return value > 0
    end)

    let total = values.reduce(0, function(sum, value)
        return sum + value
    end)

Before implementation, LUMA needs:
- First-class function values and anonymous-function syntax.
- Lexical closures with well-defined capture semantics.
- Stable map, filter and reduce behavior for empty and nested lists.
- Clear mutation rules and an immutable collection option.
- Function composition semantics and useful type inference.
- Matching interpreter/native behavior for supported callbacks.

These APIs are design sketches only. The current parser does not accept anonymous functions, and the standard library does not expose these operations.
