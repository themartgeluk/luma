# LUMA Language Support for VS Code

## Requirements

- Visual Studio Code 1.85 or newer.
- Python 3.10+ and the LUMA 0.6.0 CLI installed.
- Node/npm for installing the extension's runtime dependency during local development.

## Development install

1. Open this directory in VS Code.
2. Run `npm install`.
3. Press F5 to launch an Extension Development Host.
4. Open a `.luma` file. The extension starts `luma lsp` automatically.

## Local package install

Install VSCE, run `vsce package` from this directory, then install the generated VSIX with **Extensions: Install from VSIX...**.

Set `luma.executable` to an absolute path if the CLI is not on PATH. The extension provides Run File, Format Document, Check Project, Restart Language Server and Debug File commands.

The debugger command opens LUMA's interactive terminal debugger. VS Code's breakpoint gutter and DAP protocol are not supported yet.
