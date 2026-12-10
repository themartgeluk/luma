# LUMA

**Code should read like thought.**\n\nLUMA 0.8.0 adds LUMA UI, a declarative desktop application framework using the existing LUMA interpreter and a Tkinter/ttk renderer.

LUMA is an experimental general-purpose programming language with readable, English-like blocks, a tree-walking interpreter and an optional native compiler. Its design favors explicit statements, predictable scopes, and useful diagnostics over punctuation-heavy syntax.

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
lpm --help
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
- `luma version` or `luma --version` — show the runtime version.

## LUMA Web

LUMA Web is the native server-rendered web framework shipped with LUMA. Create a project with `luma web init my-site`, then run `luma web dev`. Pages are LUMA functions that return safe HTML element trees; routes, JSON APIs, middleware, CSS helpers, SQLite tables, CSRF-protected forms, static assets and production builds are provided by the runtime. See [the LUMA Web guide](docs/web/overview.md).

```bash
luma web init my-site
cd my-site
luma web dev
luma web build
luma web start
```

## Packages with LPM

LPM is installed alongside LUMA. Run `lpm init` to create `luma.toml`, add dependencies under `[dependencies]`, and run `lpm install`. Exact resolved versions and SHA-256 hashes are recorded in `luma.lock`; installed source packages live in `.luma/packages/`. See [the package manager guide](docs/package-manager.md). The default public registry endpoint is not yet hosted; use a compatible local or configured registry until a service is deployed.

## Developer tools\n\nLUMA 0.7.0 includes a stdio Language Server Protocol implementation, formatter, static linter, HTML API documentation generator, and interactive statement debugger. Run `luma lsp` for editor integration, `luma fmt --write` to format, `luma lint` to inspect source, `luma docs` to generate API docs, and `luma debug file.luma` to debug. The VS Code extension is in `editors/vscode`. See [developer tooling](docs/tooling/overview.md).\n\n## Documentation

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
- [Package manager](docs/package-manager.md)
- [Package format](docs/package-format.md)
- [Registry protocol](docs/registry.md)
- [Dependency management](docs/dependency-management.md)
- [Security](docs/security.md)
- [LUMA UI introduction](docs/ui/introduction.md)\n- [LUMA UI architecture](docs/ui/architecture.md)\n- [LUMA UI installation](docs/ui/installation.md)\n- [LUMA UI syntax](docs/ui/syntax.md)\n- [LUMA UI components](docs/ui/components.md)\n- [LUMA UI layouts](docs/ui/layouts.md)\n- [LUMA UI reactive state](docs/ui/state.md)\n- [LUMA UI desktop](docs/ui/desktop.md)\n- [LUMA UI mobile status](docs/ui/mobile.md)\n- [LUMA UI packaging](docs/ui/packaging.md)\n- [LUMA UI examples](docs/ui/examples.md)\n- [LUMA Web overview](docs/web/overview.md)
- [LUMA Web getting started](docs/web/getting-started.md)
- [Templates](docs/web/templates.md)
- [Components](docs/web/components.md)
- [Styling](docs/web/styling.md)
- [Routing](docs/web/routing.md)
- [Backend](docs/web/backend.md)
- [Database](docs/web/database.md)
- [Deployment](docs/web/deployment.md)
- [Developer tooling overview](docs/tooling/overview.md)
- [Language server](docs/tooling/language-server.md)
- [Formatter](docs/tooling/formatter.md)
- [Linter](docs/tooling/linter.md)
- [Debugger](docs/tooling/debugger.md)
- [VS Code](docs/tooling/vscode.md)
- [API documentation](docs/tooling/documentation.md)

## Native compilation

LUMA 0.8.0 adds an optional native compiler for a deliberately limited scalar subset. It lowers the shared parser AST into an intermediate representation, applies conservative constant folding, emits C11, and invokes Clang or GCC to produce a standalone host executable.

```bash
luma build examples/hello.luma
luma build examples/hello.luma --release
luma build examples/hello.luma --debug
luma run hello
luma clean
```

Install a C compiler (GCC on Linux, Apple Clang on macOS, or a compatible Windows toolchain). The native backend supports numeric/boolean/string/nil scalar values, scalar bindings, arithmetic, comparisons, logical operators, output, branches and loops. Collections, user functions, modules, standard-library calls and LUMA Web remain interpreter-only and produce compiler diagnostics. Native builds target the current host; cross-compilation is not implemented. See [compiler documentation](docs/compiler/architecture.md).

## Project status

LUMA 0.8.0 includes developer tooling on top of LUMA Web, a native server-rendered web framework with routing, backend handlers, SQLite, safe templates and production builds, alongside LPM package management on top of cached project modules, explicit exports, imports, and a built-in standard library. It remains an interpreter milestone, not a native compiler. The test suite covers the implemented language surface. See the documentation for precise behavior and current limits.

## License

MIT. See [LICENSE](LICENSE).
