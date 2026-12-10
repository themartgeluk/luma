# Changelog

## 1.1.0 — LUMA Server foundation

- Added a threaded HTTP server with LUMA route handlers, path/query parameters, JSON and form parsing, status/headers, HEAD/OPTIONS and static assets.
- Added ordered middleware, bounded request bodies, request IDs, structured logging hooks, a health endpoint and baseline security headers.
- Reused the existing SQLite adapter with parameterized query values.
- Added server init/dev/run/build/test CLI commands, starter template, REST API example, tests and backend documentation.
- Handler execution remains serialized because the interpreter is mutable and synchronous. Async/await, WebSockets, authentication/session flows, multipart uploads, PostgreSQL, ORM/migrations and serverless adapters are not included.

## 1.0.0 — LUMA Studio

- Added a native PySide6 desktop IDE shell with project explorer, multi-tab editor, terminal, run/check/format/debug actions, persistent settings and documentation browser.
- Added real subprocess integration with the existing stdio LUMA Language Server Protocol implementation.
- Added luma studio and the luma-studio GUI entry point via the optional studio dependency extra.
- Debugging remains terminal-based; DAP and advanced editor interactions are not included.
