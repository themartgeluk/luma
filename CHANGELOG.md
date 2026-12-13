# Changelog

## Unreleased — Phase 27 interactive REPL

- Starting `luma` without arguments now opens a persistent interactive session; variables and functions remain available between inputs.
- Added multiline block continuation, expression results, `:help`, `:clear`, `:quit`, clean EOF/Ctrl+C handling and recoverable diagnostics.
- Preserved explicit `luma --help`, `luma help`, file execution and all existing subcommands.
- Bumped the development package version to 1.3.0. The release remains pending cross-platform CI and packaging validation.


## Unreleased — Phase 24 installer and distribution

- Added a PyInstaller-based portable CLI bundle that includes its private Python runtime and the native C runtime sources.
- Added a per-user Inno Setup Windows EXE wrapper and ZIP/PowerShell fallback, plus macOS/Linux shell installers with package checksum checks, staging, rollback on failed activation, optional PATH integration and guarded file association handling.
- Added a setup manager with installation diagnostics, managed-file integrity checks, local recovery-based repair, official release discovery and explicit uninstall confirmation.
- Added platform installation guides, packaging architecture documentation, an optional bundled VS Code VSIX workflow, SHA-256 archive checksums and tag-gated release automation.
- Automatic update installation remains disabled until signed release metadata and signature verification exist. Native luma build still requires a host C compiler; the optional PySide6 Studio app is not part of the portable core package.
- Distribution and installation support is provisional until the Windows, macOS and Linux package workflows pass their isolated install/upgrade/repair/uninstall tests.

## Unreleased — Phase 23 native runtime integration

- Selected the Phase 22 ABI v2 runtime/VM chain as the authoritative native execution implementation; documented the separate, unmerged Phase 13 ABI v1 branch and migration boundary.
- Added a public native builtin registration interface and native implementations for `type`, `length`, `number`, `range`, `clock`, and `input`.
- Installed native core builtins into standalone VM globals and included their C sources in CMake, compiler links and Python package data.
- Added C runtime and interpreter/native compiler parity coverage for the supported builtin subset, plus an executable `examples/native-builtins.luma` sample.
- Added overflow guards for managed allocation, list/map growth, root stacks, native-call argument arrays and GC thresholds; exposed managed string byte length and rejected embedded-NUL numeric conversions.
- Native module imports and the interpreter's `std.*` modules remain unsupported by the standalone compiler.


## 1.2.0 — LUMA AI and machine learning foundation

- Added `std.ai` with an OpenAI-compatible chat/embeddings client, conversation history, JSON responses, SSE streaming callbacks and image input.
- Added `std.data` CSV tables, filtering, sorting, grouping and basic aggregation with project-confined file access.
- Added `std.ml` linear/logistic regression, k-nearest neighbors, decision-tree classification, k-means and a small CPU neural network, evaluation and model persistence.
- Added `std.vectors` persistent SQLite-backed vector storage and cosine similarity search.
- Added `luma ai init/test/models/run/evaluate`, four real examples, docs and mocked provider tests.
- Hosted AI uses OpenAI-compatible endpoints; local OpenAI-compatible endpoints can be configured. No provider API keys or model downloads are included.
- GPU acceleration, tensor/autograd framework, built-in model training for deep learning, agent tool orchestration and vendor-specific adapters are not included.


## 1.1.0 — LUMA Server foundation

- Added a threaded HTTP server with LUMA route handlers, path/query parameters, JSON and form parsing, status/headers, HEAD/OPTIONS and static assets.
- Added ordered middleware, bounded request bodies, request IDs, request logging, a health endpoint and baseline security headers.
- Reused the existing SQLite adapter with parameterized query values.
- Added server init/dev/run/build/test CLI commands, starter template, REST API example, tests and backend documentation.
- Handler execution remains serialized because the interpreter is mutable and synchronous. Async/await, WebSockets, authentication/session flows, multipart uploads, PostgreSQL, ORM/migrations and serverless adapters are not included.


## 1.0.0 — LUMA Studio

- Added a native PySide6 desktop IDE shell with project explorer, multi-tab editor, terminal, run/check/format/debug actions, persistent settings and documentation browser.
- Added real subprocess integration with the existing stdio LUMA Language Server Protocol implementation.
- Added `luma studio` and the `luma-studio` GUI entry point via the optional `studio` dependency extra.
- The current interactive debugger is terminal-based; DAP, advanced editor interactions, structured debugger panes and release installers are not included.
\n\n## 0.9.0 — LUMA Engine\n\n- Added the 2D simulation core, scene/object model, delta-time loop, physics integration, overlap tests and camera coordinates.\n- Added Tk Canvas desktop renderer, cached PNG/GIF image resources, keyboard/mouse input and mock backend.\n- Added game project CLI, examples, tests and engine documentation.\n- Audio, gamepad, collision response, sprite-sheet rendering and mobile backends are not yet supported.\n

## 0.8.0 — LUMA UI

- Added a declarative component model backed by the existing LUMA interpreter.
- Added a Tkinter/ttk desktop renderer, reactive state, LUMA event callbacks and a headless mock renderer.
- Added controls, layouts, scrollable views, list rendering, tables, tabs, modal dialogs and menu bars.
- Added file dialogs, clipboard, keyboard shortcuts, app icons and JSON-backed local persistence.
- Added `luma app init/dev/run/build/package` and three LUMA UI example apps.
- Added UI architecture, syntax, component, desktop, mobile-status and packaging documentation.
- Android/iOS renderers and native installers are not included in this release.

## 0.6.0 — Developer tooling

- Added a stdio LSP server with diagnostics, completion, hover, local navigation, rename, symbols, signature help and formatting.
- Added `luma fmt`, `luma lint`, `luma debug`, `luma docs`, `luma test` and `luma build` commands.
- Added an interactive interpreter-hook debugger, HTML API docs generator and VS Code extension with TextMate grammar.
- Added tooling examples, documentation and tests.

## 0.5.0 — LUMA Web
- Added the LUMA Web CLI, project generator, server-rendered page/component model, explicit routes and JSON API handlers.
- Added safe HTML escaping, route parameters, request parsing, middleware, CSRF checks, security headers and path-confined static assets.
- Added SQLite database/table helpers with parameterized values and identifier validation.
- Added development reload polling, production build output, three runnable example projects, end-to-end HTTP tests and web documentation.
- Added a native-object property bridge for runtime services without changing the LUMA grammar.



## 0.4.0 — LPM package manager
- Added the `lpm` CLI and `luma-lang` console entry point.
- Added project manifests, semantic-version requirements, deterministic lockfiles and dependency graph resolution.
- Added local file and HTTP(S) registry clients, search/info, package publishing and bearer-token authentication.
- Added safe package archive creation/extraction, SHA-256 verification, path validation, size limits and an offline archive cache.
- Integrated installed package modules with LUMA imports.
- Added package manager, package format, registry, dependency and security documentation plus local package examples.

## 0.3.0 — Modules and standard library
- Added project modules, imports, explicit exports, caching and circular-import diagnostics.
- Added native standard-library modules for math, strings, JSON, files, dates, random, system and collections.

## 0.2.0
- Core language, interpreter, CLI, diagnostics, and standard built-ins.
