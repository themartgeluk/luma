# Error handling

**Status: basic structured handling is implemented in the interpreter.** LUMA supports `try`, `catch`, `finally` and `throw`. Native compilation rejects these constructs explicitly for now.

```luma
try
    throw "network unavailable"
catch error
    say "Problem: {error.message}"
    say error.kind
finally
    say "Finished."
end
```

A caught thrown value is exposed as an error object with `message`, `kind` and `line` fields. Runtime errors raised inside the try block are also catchable and are exposed with the same fields. The catch binding is scoped to the catch block.

The `catch` clause handles both thrown values and runtime errors even when its body is empty; whether a catch exists is distinct from whether it contains statements. Without a catch, a `finally`-only construct runs cleanup and then lets the error propagate. The `finally` block runs after successful execution, after a handled error, and while an unhandled error propagates. A thrown value that is not caught becomes a source-located runtime error.

## Current boundaries

- `throw` accepts any expression; thrown values are converted to text for the error message.
- Runtime error values currently use a small object representation rather than user-defined error classes.
- Custom error types, typed catch clauses, rethrow syntax, error propagation operators and structured stack traces are not implemented.
- Error handling is interpreter-only. The native compiler rejects `try`, `catch`, `finally` and `throw` rather than generating incorrect code.
