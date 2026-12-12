# Functional programming — design note

**Status: function values and lexical closures are implemented; higher-order collection APIs are not.**

The ABI v2 native runtime and VM support function values and closures, and the interpreter supports named calls and ordinary functions. The current parser does not yet accept anonymous function expressions, and lists do not expose callback-driven `map`, `filter` or `reduce` operations.

Proposed API sketch (not executable yet):

    let doubled = values.map(function(value)
        return value * 2
    end)

    let positives = values.filter(function(value)
        return value > 0
    end)

    let total = values.reduce(0, function(sum, value)
        return sum + value
    end)

Before adding these APIs, LUMA needs:
- Anonymous-function syntax and exact closure-capture semantics in the interpreter.
- Stable map/filter/reduce behavior for empty and nested lists.
- Clear mutation rules and an immutable collection option.
- Function type contracts that can describe callback inputs and outputs.
- Matching interpreter/native behavior for supported callbacks.

These APIs are design sketches only. Do not treat them as implemented because ordinary functions and closures are available.
