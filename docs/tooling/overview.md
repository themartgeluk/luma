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