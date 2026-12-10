# Formatter

Run `luma fmt --write`, `luma fmt --check`, or `luma fmt path/to/file.luma`. Default indentation is four spaces; use `--indent N` to override it, or set `[format] indent = 2` in `luma.toml` (allowed range: 1–8). The formatter normalizes indentation, common operator/comma spacing and declaration spacing while retaining comments and string contents. It is deterministic and idempotent.

This first formatter is deliberately whitespace-oriented, not an AST pretty-printer. It does not reorder statements or rewrite expressions. Review formatting around unusual multiline strings or complex inline comments before adopting it repository-wide.