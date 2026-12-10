# Architecture

1. **Lexer** converts source characters into tokens with line and column locations.
2. **Parser** builds an abstract syntax tree using recursive-descent statements and precedence-based expressions.
3. **Environment** stores variables with parent scopes.
4. **Interpreter** evaluates expressions and executes statements.
5. **CLI** loads source files and runs or checks them.

The current `check` command validates lexical and syntactic structure. Name resolution and type validation are not yet a separate static-analysis pass; unresolved names are reported at runtime.
