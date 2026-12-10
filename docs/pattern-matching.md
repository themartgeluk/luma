# Pattern matching

**Status: implemented subset in the interpreter; native compilation is not yet supported.**

Match evaluates its subject once and executes the first matching case:

    enum Status
        waiting
        running
        completed
    end

    let current = Status.running
    match current
        case Status.waiting
            say "Waiting..."
        case Status.running
            say "Running..."
        case Status.completed
            say "Finished!"
    end

The current implementation supports:
- Literal patterns (numbers, strings, booleans and nil).
- Qualified payload-free enum variants.
- The wildcard underscore.
- An optional otherwise fallback.
- Exhaustiveness checking for enum matches without a wildcard or fallback.

The checker rejects incompatible pattern types, unknown enum variants, duplicate enum cases and non-exhaustive enum matches.

## Not implemented

Destructuring, associated-data patterns, type patterns, optional-value patterns, guards, bindings, nested patterns and match expressions are not implemented. The native compiler rejects match statements rather than silently lowering them incorrectly.
