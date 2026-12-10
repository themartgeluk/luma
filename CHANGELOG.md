# Changelog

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
