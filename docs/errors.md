# Errors and diagnostics

LUMA reports lexical, syntax, and runtime errors with a category, explanation, filename, line, and column. When source text is available, the diagnostic includes the offending line and a caret.

Example:

```text
Runtime error: Undefined variable 'missing' (sample.luma:2:5)
  say missing
      ^
```

Common errors include unexpected characters, unterminated strings, malformed expressions, undefined variables, attempts to reassign constants, invalid operand types, invalid function calls, invalid collection indexes, and division by zero.

`luma check file.luma` validates tokenization and syntax without executing the program. Runtime errors are reported when the program is run.
