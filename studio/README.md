# LUMA Studio

LUMA Studio is the official native desktop IDE for the LUMA programming language. It is built with **Python + PySide6/Qt Widgets**. It is a real desktop application, not a browser-based IDE. It reuses the existing LUMA runtime and CLI.

## Installation

Requires Python 3.10+ and an installed LUMA distribution. From a LUMA source checkout:

```bash
python -m pip install -e ".[studio]"
luma studio
```

The optional extra installs PySide6. The source/development entry point `luma-studio` is installed with the extra. The macOS standalone build bundles the GUI runtime and portable LUMA engine; users do not need to install Python or the LUMA CLI separately.

## Development

```bash
python -m pip install -e ".[studio]"
python -m compileall -q src/luma
python -m unittest discover -s tests -p test_studio.py -v
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p test_studio_gui.py -v
```

## Implemented

- Native Qt main window, menu/toolbar, status bar and dockable terminal.
- Dark LUMA Studio theme.
- File/folder project explorer with open, create, rename and delete-confirmation operations.
- Multi-tab editor, dirty file tracking, save/save-all, current-line highlight, automatic Tab indentation and basic LUMA syntax highlighting. Line-number gutter, folding and multi-cursor editing are not implemented.
- Existing Language Server via `luma lsp` subprocess. JSON-RPC Content-Length framing, document open/change/close, publishDiagnostics and request infrastructure.
- Run current file, lint/check project, format through existing `format_source`, and interactive terminal debugger via `luma debug`.
- Recent project list and user settings in the OS user configuration directory.
- Repository Markdown documentation browser.
- Project templates using existing `luma app init`, `luma game init` and `lpm init` where available.

## Language intelligence

The backend LUMA LSP already supports diagnostics, completion, hover, go-to-definition, references, rename, document/workspace symbols, signature help, formatting and lint code actions. Studio launches that actual server. In this initial GUI, LSP diagnostics are wired into the open editor tooltip/status bar; the LSP request transport is available but completion/hover/navigation UI, semantic tokens and a dedicated Problems panel are not yet integrated. Do not treat all advertised LSP capabilities as fully surfaced IDE workflows yet.

## Debugger

Studio runs the existing interactive `luma debug path/to/file.luma` command in its terminal. The debugger supports actual statement-boundary stepping, breakpoints by source line, continue, step/next/out, current-scope vars and current function-depth display. It is not a Debug Adapter Protocol server. Studio does not yet provide editor gutter breakpoint controls, pause/continue toolbar state, structured call-stack or variable panes.

## Configuration

Settings are stored at:
- Windows: `%APPDATA%/LUMA Studio/settings.json`
- macOS: `~/Library/Application Support/LUMA Studio/settings.json`
- Linux: `$XDG_CONFIG_HOME/LUMA Studio/settings.json`, default `~/.config/LUMA Studio/settings.json`

Settings include LUMA executable, theme, editor font size, recent projects and panel sizes. The Preferences dialog currently configures the LUMA executable. Dark theme is the current implemented theme.

## Keyboard shortcuts

- Ctrl+O: Open file
- Ctrl+Shift+O: Open project folder
- Ctrl+S: Save
- Ctrl+Shift+S: Save all
- Ctrl+N: New file
- F5: Run current file
- F6: Debug current file
- Ctrl+Shift+B: Lint/check project
- Shift+Alt+F: Format current file
- Ctrl+Q: Quit

## Supported platforms

PySide6 provides Windows, macOS and Linux Qt support. The standalone app packaging workflow builds and smoke-tests an Apple Silicon macOS `.app`, `.dmg`, and `.pkg`. Windows and Linux remain source/development installs in this phase.

## Packaging

The macOS distribution workflow creates a standalone `LUMA Studio.app`, a drag-and-drop `.dmg`, and an installer `.pkg` for Apple Silicon. See [the macOS Studio installation guide](../docs/install/macos-studio.md). The app includes the LUMA CLI runtime and documentation. CI artifacts are not Developer ID signed or notarized unless a release explicitly states otherwise.

## Known limitations

No full editor gutter/line numbers/folding/multi-cursor engine, no integrated completion popup or navigation UI, no Problems panel, no DAP, no gamepad-specific tooling, no extension execution host, no visual drag-resize explorer split panes beyond Qt dock/splitter controls, no language-specific project-wide indexing. Shell commands are passed to the OS shell; only use trusted projects and commands. Closing tabs with unsaved edits asks whether to save but the initial dialog is simplified.

