# LUMA

**Code should read like thought.**

LUMA 1.2.0 adds **LUMA AI**, a provider-independent AI and machine-learning foundation, alongside LUMA Server, LUMA Studio, LUMA Engine and LUMA UI.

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
- Source-aware lexical, syntax, static type, and runtime diagnostics.\n- Optional static annotations, inference, generic collection annotations, optional/union types, typed function contracts and named user-function arguments.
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
- [Types and values](docs/types.md)\n- [Advanced language features (Phase 14 status)](docs/advanced-language.md)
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

LUMA 0.8.0 includes an optional native compiler for a deliberately limited scalar subset. It lowers the shared parser AST into an intermediate representation, applies conservative constant folding, emits C11, and invokes Clang or GCC to produce a standalone host executable.

```bash
luma build examples/hello.luma
luma build examples/hello.luma --release
luma build examples/hello.luma --debug
luma run hello
luma clean
```

Install a C compiler (GCC on Linux, Apple Clang on macOS, or a compatible Windows toolchain). The native backend supports numeric/boolean/string/nil scalar values, scalar bindings, arithmetic, comparisons, logical operators, output, branches and loops. Collections, user functions, modules, standard-library calls and LUMA Web remain interpreter-only and produce compiler diagnostics. Native builds target the current host; cross-compilation is not implemented. See [compiler documentation](docs/compiler/architecture.md).

## Native runtime foundation (experimental)

The `native/runtime` directory contains a separately buildable C11 runtime library with tagged values, strings, lists, objects, explicit GC roots, a mark-and-sweep collector and native function-call support. Build it without Python:

```bash
cmake -S native/runtime -B build/native-runtime
cmake --build build/native-runtime
ctest --test-dir build/native-runtime --output-on-failure
```

This library is not yet connected to the LUMA compiler or source execution pipeline. The existing `luma build` command still uses the Python frontend and its native backend still supports only the documented scalar subset. The full interpreter, CLI, standard library, Studio, AI, UI, game and web/server features still require Python. LUMA is not yet self-hosting. See [the Phase 13 native-core status](docs/compiler/native-core-phase13.md), [memory model](docs/compiler/memory-management.md) and [self-hosting roadmap](docs/compiler/native-core-phase13.md#self-hosting-stages).

## Project status

LUMA is an experimental language. The interpreter supports the documented language runtime; LUMA Web, LPM, developer tooling, the scalar native compiler and the first Tk desktop UI backend are separate features with their own documented compatibility boundaries. Read the relevant guides for platform and feature support rather than assuming every backend supports every language feature.

## License

MIT. See [LICENSE](LICENSE).
