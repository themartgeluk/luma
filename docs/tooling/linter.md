# Linter

Run `luma lint` or `luma lint src --format json`. Current rules detect unused declarations/imports, unreachable statements after terminal control flow, suspicious literal comparisons, incompatible literal addition and literal division by zero.

Suppress one diagnostic with a preceding comment such as `# luma: ignore unused-variable`, or use the LSP quick-fix action. Configure severities in `luma.toml`:

```toml
[lint.rules.unused-variable]
severity = "off"
[lint.rules.division-by-zero]
severity = "error"
```

The linter is a conservative static checker, not a full type checker. Its current unused-name analysis is file-level and may not understand every nested scope.