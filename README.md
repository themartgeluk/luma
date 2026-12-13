# LUMA

**Code should read like thought.**

LUMA 1.3.0 adds an interactive persistent REPL alongside **LUMA AI**, a provider-independent AI and machine-learning foundation, alongside LUMA Server, LUMA Studio, LUMA Engine and LUMA UI.

LUMA is an experimental general-purpose programming language with readable, English-like blocks, a tree-walking interpreter and an optional native compiler. Its design favors explicit statements, predictable scopes, and useful diagnostics over punctuation-heavy syntax.

## Portable installation

LUMA's Phase 24 distribution workflow builds self-contained CLI archives for Windows x64 (Inno Setup EXE installer and ZIP fallback), macOS Apple Silicon and Linux x86_64. The portable CLI bundles its Python runtime, so end users do not need to install Python to run .luma programs. macOS/Linux are TAR.GZ archives; Windows also has a per-user EXE installer. No MSI/PKG/DEB/RPM packages are claimed. All three Phase 24 package targets and their isolated install/upgrade/repair/uninstall tests passed on the current CI head. See the [supported-platform matrix](docs/install/supported-platforms.md) for exact coverage and remaining limitations.

See the [installation guide](docs/install/installation.md), [supported platforms](docs/install/supported-platforms.md), [updating](docs/install/updating.md), and [uninstalling](docs/install/uninstalling.md). No stable public release is implied by a branch build; use only artifacts from a successful packaging workflow or a future official GitHub Release.

The native build command still invokes a system Clang or GCC compiler. Ordinary interpreter execution does not.

## Quick start

Source/development installation requires Python 3.10 or newer.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -e .
luma
# Opens the interactive LUMA prompt; enter :help for commands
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

## LUMA UI

LUMA UI builds graphical desktop applications using ordinary LUMA functions, declarative components and reactive state. The current renderer maps the component model to real Tkinter/ttk widgets. It includes layouts, controls, lists, tables, tabs, dialogs, menu bars, file dialogs, clipboard access, keyboard shortcuts, icons and JSON-backed local application data.

```bash
luma app init my-app
cd my-app
luma app dev
luma app build
luma app package
```

Three example projects are included:

- `examples/ui/calculator`
- `examples/ui/notes`
- `examples/ui/task-manager`

Install Python with Tcl/Tk support to run desktop windows. Linux Tkinter bindings may require a separate system package such as `python3-tk`. Linux is the CI-verified host for this release; Windows and macOS have not yet been tested in CI. Android and iOS are not supported. App build/package currently produce portable source bundles, not standalone executables or native installers.

Start with the [LUMA UI introduction](docs/ui/introduction.md), [architecture](docs/ui/architecture.md), [component reference](docs/ui/components.md), and [examples](docs/ui/examples.md).

## LUMA Engine\n\nLUMA Engine provides a 2D scene/object model, delta-time update loop, keyboard and mouse-button input, simple body integration, rectangle/circle overlap queries, camera offsets, cached PNG/GIF image resources and a Tk Canvas renderer. It uses the existing LUMA interpreter and includes a headless mock backend.\n\n```bash\nluma game init my-game\ncd my-game\nluma game dev\nluma game build\n```\n\nExamples: `examples/games/platformer`, `examples/games/top-down`, and `examples/games/arcade-shooter`. Audio, gamepad, collision response, sprite-sheet rendering, hot reload, mobile renderers and native installers are not implemented yet. See [the LUMA Engine guide](docs/game/introduction.md).\n\n## LUMA Studio

Install the optional desktop dependency and launch the native IDE:

```bash
pip install -e ".[studio]"
luma studio
# or launch the GUI entry point:
luma-studio
```

Studio reuses the LUMA interpreter, CLI and actual stdio Language Server. It includes a project explorer, multi-tab editor, terminal, run/check/format/debug commands, settings and a repository documentation browser. It requires LUMA to be installed separately. Debugging uses the existing interactive terminal debugger; this is not yet a DAP integration. Read [studio/README.md](studio/README.md) for precise capabilities and limitations.

## LUMA AI

LUMA AI includes OpenAI-compatible chat and embedding requests, conversation history, structured JSON responses, streaming callbacks, image input, CSV data tables, practical CPU machine-learning algorithms and persistent vector search.

```bash
luma ai init my-ai-project
cd my-ai-project
cp .env.example .env
luma ai test
luma ai run
```

Configure `[ai]` in `luma.toml` or set `LUMA_AI_MODEL`, `LUMA_AI_BASE_URL` and the API key environment variable. Local inference works with an OpenAI-compatible endpoint. The built-in ML algorithms are implemented in Python and CPU-only; the neural network is a small one-hidden-layer educational model, not a deep-learning framework. See [LUMA AI documentation](docs/ai/overview.md) and examples under `examples/ai/`.

## LUMA Server

LUMA Server provides threaded HTTP connections, LUMA-defined API routes, JSON and form request parsing, middleware, bounded request bodies, static files, request IDs, health checks and access to the existing SQLite adapter.

```bash
luma server init my-api
cd my-api
luma server dev
```

The interpreter is synchronous and mutable, so route handler execution is serialized behind a lock. Async/await, WebSockets, authentication/session primitives, multipart uploads, PostgreSQL, ORM models and migrations are not implemented. See [LUMA Server documentation](docs/server/overview.md) and the [REST API example](examples/server/rest-api).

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

LPM is installed alongside LUMA. Run `lpm init` to create `luma.toml`, add dependencies under `[dependencies]`, and run `lpm install`. Exact resolved versions and SHA-256 hashes are recorded in `luma.lock`; installed source packages live in `.luma/packages/`. LUMA UI application bundles include installed packages and the lockfile. The default public registry endpoint is not yet hosted; use a compatible local or configured registry until a service is deployed. See [the package manager guide](docs/package-manager.md).

## Developer tools

LUMA 1.0.0 includes a stdio Language Server Protocol implementation, formatter, static linter, HTML API documentation generator, and interactive statement debugger. Run `luma lsp` for editor integration, `luma fmt --write` to format, `luma lint` to inspect source, `luma docs` to generate API docs, and `luma debug file.luma` to debug. The VS Code extension is in `editors/vscode`. See [developer tooling](docs/tooling/overview.md).

## Documentation

- [Syntax](docs/syntax.md)
- [Types and values](docs/types.md)
- [Advanced language features](docs/advanced-language.md)
- [Structs and enums](docs/structs-and-enums.md)
- [Pattern matching](docs/pattern-matching.md)
- [Interfaces](docs/interfaces.md)
- [Structured error handling](docs/error-handling.md)
- [Async design (not implemented)](docs/async-design.md)
- [Phase 25 reconciliation status](docs/phase25-language-feature-reconciliation.md)
- [Functions and built-ins](docs/functions.md)
- [Control flow](docs/control-flow.md)
- [Errors](docs/errors.md)
- [Architecture](docs/architecture.md)
- [Native runtime unification audit](docs/native-runtime-unification-phase23.md)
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
- [LUMA Engine introduction](docs/game/introduction.md)
- [LUMA Engine syntax](docs/game/syntax.md)
- [LUMA Engine rendering](docs/game/rendering.md)
- [LUMA Engine objects and scenes](docs/game/objects-scenes.md)
- [LUMA Engine input and audio](docs/game/input-audio.md)
- [LUMA Engine CLI and platforms](docs/game/cli-platforms.md)
- [LUMA UI introduction](docs/ui/introduction.md)
- [LUMA UI architecture](docs/ui/architecture.md)
- [LUMA UI installation](docs/ui/installation.md)
- [LUMA UI syntax](docs/ui/syntax.md)
- [LUMA UI components](docs/ui/components.md)
- [LUMA UI layouts](docs/ui/layouts.md)
- [LUMA UI reactive state](docs/ui/state.md)
- [LUMA UI desktop](docs/ui/desktop.md)
- [LUMA UI mobile status](docs/ui/mobile.md)
- [LUMA UI packaging](docs/ui/packaging.md)
- [LUMA UI examples](docs/ui/examples.md)
- [LUMA AI](docs/ai/overview.md)
- [AI providers](docs/ai/providers.md)
- [Machine learning](docs/ai/machine-learning.md)
- [Data science](docs/ai/data-science.md)
- [Vector storage](docs/ai/vectors.md)
- [AI security](docs/ai/security.md)
- [LUMA Server](docs/server/overview.md)
- [LUMA Web overview](docs/web/overview.md)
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

LUMA includes a C11 native compiler and standalone runtime. It lowers the shared frontend into verified VM bytecode, then links the generated program with the C11 value runtime, VM and native core builtin layer. Executables run without Python or the LUMA package after compilation.

```bash
luma build examples/hello.luma
luma build examples/native-builtins.luma
luma build examples/hello.luma --release
luma build examples/hello.luma --debug
luma run hello
luma clean
```

The native backend supports scalar values, arithmetic and control flow, list/object literals and mutation, named functions, recursion, function values and lexical closures. [The native builtin example](examples/native-builtins.luma) demonstrates `type`, `length`, `number` and `range`. Its current core builtins are `type`, `length`, `number`, `range`, `clock` and `input`; the `say expression` statement is supported. Imports and `std.*` modules, `text`, `random`, callable `say(...)`, default/named parameters and other unsupported constructs remain interpreter-only and are rejected or reported rather than silently approximated. See [compiler architecture](docs/compiler/architecture.md), [native backend](docs/compiler/native-backend.md), and [runtime unification audit](docs/native-runtime-unification-phase23.md).

## Project status

LUMA is an experimental language. The interpreter supports the documented language runtime; LUMA Web, LPM, developer tooling, the native compiler and the first Tk desktop UI backend are separate features with their own documented compatibility boundaries. Read the relevant guides for platform and feature support rather than assuming every backend supports every language feature.

## License

MIT. See [LICENSE](LICENSE).
