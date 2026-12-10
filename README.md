# LUMA

**Code should read like thought.**

LUMA 1.1.0 adds **LUMA Server**, a synchronous HTTP backend foundation, alongside LUMA Studio, LUMA Engine, LUMA UI and LUMA Web.

LUMA is an experimental general-purpose programming language with readable, English-like blocks, a tree-walking interpreter and an optional native compiler.

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
luma examples/core.luma
luma check examples/collections.luma
```

## LUMA Server

LUMA Server adds a threaded HTTP listener, LUMA route handlers, JSON request/response support, middleware, bounded bodies, static files, health checks, request IDs, logging and access to the existing SQLite adapter.

```bash
luma server init my-api
cd my-api
luma server dev
```

See [LUMA Server documentation](docs/server/overview.md) and the runnable [REST API example](examples/server/rest-api).

**Current boundaries:** LUMA handler execution is serialized behind a lock because the interpreter is not concurrency-safe. Async/await, WebSockets, authentication/session primitives, multipart uploads, PostgreSQL, ORM models and migrations are not implemented. The server build creates a validated source bundle, not a native executable. Do not treat this as a certified serverless runtime.

## LUMA UI

LUMA UI builds desktop applications using declarative components and reactive state. It uses Tkinter/ttk and includes layouts, controls, lists, tables, tabs, dialogs, file dialogs, clipboard, keyboard shortcuts and JSON-backed local persistence.

```bash
luma app init my-app
cd my-app
luma app dev
luma app build
luma app package
```

Android/iOS renderers and native installers are not included.

## LUMA Engine

LUMA Engine provides a 2D scene/object model, delta-time loop, keyboard and mouse-button input, simple body integration, overlap queries, camera offsets, cached PNG/GIF resources and a Tk Canvas renderer. Audio, gamepad, collision response, sprite-sheet rendering, hot reload and mobile backends are not implemented.

## LUMA Studio

Install the optional desktop dependency and launch the native IDE:

```bash
pip install -e ".[studio]"
luma studio
```

Studio includes a project explorer, multi-tab editor, terminal, run/check/format/debug actions, settings and a documentation browser. The debugger remains terminal-based; this is not DAP.

## LUMA Web

LUMA Web provides server-rendered pages, routes, JSON APIs, middleware, CSS helpers, SQLite helpers, CSRF-protected forms, static assets and source builds.

```bash
luma web init my-site
cd my-site
luma web dev
```

## Packages and developer tools

LPM provides manifests, lockfiles, dependency resolution and package archives. Developer tools include a stdio LSP, formatter, linter, API documentation generator and interactive terminal debugger.

## Documentation

- [Language syntax](docs/syntax.md)
- [Architecture](docs/architecture.md)
- [Standard library](docs/standard-library.md)
- [Package manager](docs/package-manager.md)
- [LUMA Server](docs/server/overview.md)
- [LUMA Web](docs/web/overview.md)
- [LUMA UI](docs/ui/introduction.md)
- [LUMA Engine](docs/game/introduction.md)
- [LUMA Studio](studio/README.md)
- [Developer tooling](docs/tooling/overview.md)

## Native compilation

The native compiler supports a limited scalar subset and emits host-native C11 executables. Collections, user functions, modules, standard-library calls and framework runtimes remain interpreter-only.

## Project status

LUMA is experimental. Consult each subsystem's documentation for supported features and limitations; no claim of complete framework, async or cross-platform compatibility is implied.

## License

MIT. See [LICENSE](LICENSE).
