# LUMA

**Code should read like thought.**

LUMA is an experimental general-purpose programming language with readable, English-like blocks and a small tree-walking interpreter. Its design favors explicit statements, predictable scopes, and useful diagnostics over punctuation-heavy syntax.

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -e .
luma examples/core.luma
luma check examples/collections.luma
```

To run from a source checkout without installing the command:

```bash
PYTHONPATH=src python -m luma.cli run examples/core.luma
```

## A taste of LUMA

```luma
constant PI = 3.14159
let name = "LUMA"
let scores = [80, 95, 72]

function greet(person, greeting = "Hello")
    return "{greeting}, {person}!"
end

say greet(name)

let index = 0
while index < scores.length
    let score = scores[index]
    if score >= 90
        say "Excellent: {score}"
    otherwise if score >= 70
        say "Good: {score}"
    otherwise
        say "Keep practicing"
    end
    set index += 1
end
```

## Language features

- Numbers, strings, booleans, `nil`, mutable lists, and objects.
- `let` declarations, immutable bindings with `constant`, and `set` reassignment.
- Arithmetic, exponentiation, comparison, equality, and short-circuit logical operators.
- Compound assignment: `+=`, `-=`, `*=`, `/=`, `**=`.
- Interpolation, escapes, and triple-quoted multiline strings.
- `if` / `otherwise if` / `otherwise` / `end`.
- `repeat N times`, `while`, `break`, and `continue`.
- Lexically scoped functions, recursion, return values, and optional parameters.
- List/object indexing and properties, plus built-in collection and string methods.
- Built-ins: `say`, `input`, `length`, `type`, `number`, `text`, `random`, `range`, `clock`.
- Source-aware lexical, syntax, and runtime diagnostics.
- Project-relative module imports, aliases, selective imports, exports, caching, and circular-import detection.
- Standard library modules for math, strings, JSON, files, dates, randomness, system information, and collections.

## CLI

- `luma file.luma` or `luma run file.luma` — execute a program.
- `luma check file.luma` — tokenize and parse without running.
- `luma version` or `luma --version` — show the version.

## Documentation

- [Syntax](docs/syntax.md)
- [Types and values](docs/types.md)
- [Functions and built-ins](docs/functions.md)
- [Control flow](docs/control-flow.md)
- [Errors](docs/errors.md)
- [Architecture](docs/architecture.md)
- [Modules](docs/modules.md)
- [Imports](docs/imports.md)
- [Standard library](docs/standard-library.md)
- [Filesystem](docs/filesystem.md)
- [Project structure](docs/project-structure.md)

## Project status

LUMA 0.3.0 adds cached project modules, explicit exports, imports, and a built-in standard library. It remains an interpreter milestone, not a native compiler. The test suite covers the implemented language surface. See the documentation for precise behavior and current limits.

## License

MIT. See [LICENSE](LICENSE).
