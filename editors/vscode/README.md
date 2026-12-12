# LUMA Language Support for VS Code

## Requirements

- Visual Studio Code 1.85 or newer.
- The LUMA CLI installed. A portable LUMA package includes its own runtime; Python 3.10+ is needed only for a Python/source installation.
- Node/npm for local extension development and packaging.

## Development install

1. Open this directory in VS Code.
2. Run `npm install`.
3. Press F5 to launch an Extension Development Host.
4. Open a `.luma` file. The extension starts `luma lsp` automatically.

## Local package install

Install VSCE, run `vsce package` from this directory, then install the generated VSIX with **Extensions: Install from VSIX...**.

Set `luma.executable` to the full executable path if the CLI is not on PATH. Paths containing spaces are supported; the extension launches LUMA directly rather than building a shell command. The extension provides Run File, Format Document, Check Project, Restart Language Server and Debug File commands.

The debugger command opens LUMA's interactive terminal debugger. VS Code's breakpoint gutter and DAP protocol are not supported yet.
