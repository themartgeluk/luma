# Errors and exception handling

LUMA reports errors from multiple stages. Lexer, parser and static-checker diagnostics include source locations; runtime errors include the source file and line/column information when available.

## Error stages

1. **Lexing** — invalid characters, unfinished escapes or unterminated strings.
2. **Parsing** — invalid grammar, missing delimiters, invalid assignment targets or missing `end`.
3. **Static checking** — incompatible annotated values, invalid function contracts, duplicate declarations and invalid type/interface usage.
4. **Runtime** — undefined names, invalid calls, bad indexes/properties, arithmetic failures and explicit thrown values.
5. **Native compilation** — constructs outside the supported native subset are rejected with diagnostics.

## try, catch and finally

```luma
try
    let value = number("not a number")
    say value
catch error
    say error.message
finally
    say "Cleanup runs"
end
```

The catch variable is optional; when omitted, its name defaults to `error`. The interpreter binds a caught error as an object containing `message`, `kind` and `line`.

A `try` block must contain a `catch`, a `finally`, or both. The `finally` block executes when control leaves the try/catch construct, including when an exception propagates.

The interpreter catches explicit LUMA thrown values and LUMA runtime errors. Other host exceptions are not guaranteed to be converted into catchable LUMA errors.

## throw

```luma
throw "Invalid configuration"
```

The expression after `throw` is evaluated and propagated as a LUMA-thrown value. If it is not caught, program execution ends with an uncaught-error diagnostic.

## Error object fields

For a caught explicit thrown value, the current interpreter exposes:
- `message`: display text of the thrown value;
- `kind`: `"ThrownError"`;
- `line`: source line.

For a caught LUMA runtime error:
- `message`: runtime error message;
- `kind`: `"RuntimeError"`;
- `line`: reported source line.

## Limitations

Structured exception handling is interpreter-only. The native compiler currently rejects `try`, `catch`, `finally` and `throw`. There is no documented async exception propagation or exception class hierarchy.
