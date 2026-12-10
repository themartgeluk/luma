# Diagnostics and error reporting

LUMA's frontend errors carry a category, stable diagnostic code, message, filename, line and column. When source text is available, the formatter includes the relevant line and a caret. Diagnostics may also carry an optional correction suggestion.

| Category | Code | Produced by |
|---|---|---|
| Lexical error | `LUMA1001` | Lexer |
| Syntax error | `LUMA2001` | Parser |
| Runtime error | `LUMA3001` | Interpreter runtime |

Example shape:

```text
Syntax error [LUMA2001]: Expected expression (main.luma:3:9)
  say 2 +
          ^
```

Codes are category-level identifiers in this release, not yet unique identifiers for every individual diagnostic. The native compiler and ecosystem tools still have some independent error types and formatting. A future diagnostics API should unify those without removing the existing human-readable message.

When adding an error:
- Raise a LUMA-specific exception for expected user-facing failures.
- Preserve the original filename, line, column and source where available.
- Do not expose raw tracebacks in normal CLI output.
- Include a suggestion only when it is reliable; never guess a correction.
- Add a regression test for the code and rendered context.
