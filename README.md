# LUMA

**A language built for clarity.**

LUMA is an experimental, general-purpose programming language with English-like syntax, readable blocks, a real lexer, recursive-descent/Pratt parser, AST, semantic checks, and tree-walking interpreter.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -e .
luma examples/hello.luma
luma check examples/hello.luma
```

Without installing:

```bash
PYTHONPATH=src python -m luma.cli examples/hello.luma
```

## Example

```luma
let name = "LUMA"
say "Hello, {name}!"

function greet(person)
    return "Welcome, {person}!"
end

say greet("World")

repeat 3 times
    say "Keep it clear."
end
```

## Current language surface

- `let name = expression` declarations and reassignment
- `say expression` output
- numbers, strings, booleans (`true`, `false`), and `nil`
- arithmetic, comparisons, equality, and boolean operators (`and`, `or`, `not`)
- string interpolation with `{name}` and `{expression}`
- `if` / `otherwise` / `end`
- named functions, parameters, `return`
- `repeat N times` loops
- `#` line comments
- built-ins: `say` statement, `clock()` function

## Project status

This is the first interpreter milestone, not a native compiler. The language is intentionally small and explicit. See `docs/` for the grammar and architecture. The test suite is the executable specification for supported behavior.

## License

MIT. See [LICENSE](LICENSE).
