# Architecture

1. `lexer.py` converts source text to positioned tokens.
2. `parser.py` builds typed AST nodes using recursive-descent statements and a precedence parser for expressions.
3. `ast_nodes.py` defines the language's syntax tree.
4. `environment.py` stores lexical bindings and constant metadata.
5. `runtime.py` defines user functions, native functions, and bound collection/string methods.
6. `interpreter.py` evaluates expressions and executes statements with scoped environments and structured control-flow signals.
7. `errors.py` formats source-aware lexical, syntax, and runtime diagnostics.
8. `cli.py` provides `run`, `check`, and `version` commands.

The runtime intentionally has no filesystem, network, process, or arbitrary host-language access.
