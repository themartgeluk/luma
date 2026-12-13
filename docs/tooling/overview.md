# LUMA Developer Tools

LUMA 0.6.0 adds tooling built on the existing lexer, parser, AST and interpreter.

- `luma lsp`: stdio Language Server Protocol process.
- `luma fmt [paths] [--check|--write]`: stable whitespace formatter.
- `luma lint [paths]`: static checks with optional [lint] config in luma.toml.
- `luma debug file.luma`: interactive statement debugger with real interpreter hooks.
- `luma docs [path] --output docs/api`: HTML function reference generator.
- `luma test`: run the project unittest suite; `luma build`: validate all project source files.

The LSP implements initialization, incremental text synchronization, diagnostics, completion, hover, local definition/references/rename, symbols, signature help and formatting. Unsupported code actions currently return an empty list. Workspace symbols cover open documents. It is intentionally resilient to incomplete source: parser errors become diagnostics rather than terminating the server.

Install with `pip install -e .`. Start the server using `luma lsp`.
## Interactive REPL

Run `luma` with no arguments to start a persistent interactive session. Variables, functions and other top-level declarations remain available until the session ends. Expressions entered on their own display their result. Multiline blocks use the `...>` continuation prompt and are submitted when their matching `end` is entered.

```text
luma> let name = "LUMA"
luma> name
LUMA
luma> function greet(person)
...>     say "Hello, {person}"
...> end
luma> greet(name)
Hello, LUMA
luma> :quit
Goodbye!
```

Use `:help` for the command summary, `:clear` to clear the terminal, and `:quit` (or `exit` / `quit`) to leave. Ctrl+C cancels the current multiline input; Ctrl+D or end-of-file exits. Syntax and runtime errors do not close the session. `luma --help` and `luma help` still show CLI help; file execution and subcommands are unchanged.
