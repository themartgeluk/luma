# LUMA

**Code should read like thought.**

LUMA 1.0.0 adds **LUMA Studio**, an optional native desktop IDE built with PySide6. It reuses the LUMA interpreter, CLI, formatter, linter, terminal debugger and stdio Language Server Protocol implementation.

## LUMA Studio

Install the desktop extra and launch Studio:

```bash
pip install -e ".[studio]"
luma studio
# or:
luma-studio
```

Studio provides a native Qt desktop shell with a project explorer, multi-tab code editor, LUMA syntax highlighting, integrated command terminal, project/file operations, run/check/format/debug actions, documentation viewer, persistent preferences and real LSP diagnostics. See [studio/README.md](studio/README.md).

The debugger invokes the existing interactive `luma debug` terminal tool. It is not a DAP client. See the Studio guide for exact boundaries and platform support.

## Other LUMA tools

- LUMA Engine: `luma game init`, `dev`, `run`, `build`.
- LUMA UI: `luma app init`, `dev`, `run`, `build`, `package`.
- LUMA Web, LPM, native compiler, LSP, formatter, linter and docs generator remain available.

LUMA Studio requires LUMA itself to be installed in the selected Python environment. The Qt dependency is optional and is installed via `.[studio]`.
