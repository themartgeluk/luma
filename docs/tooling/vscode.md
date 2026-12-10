# Visual Studio Code

From the repository, open `editors/vscode` in VS Code and run `npm install`. Press F5 to launch an Extension Development Host. The extension registers `.luma` files, TextMate highlighting, LSP diagnostics/completion/hover/navigation/formatting and commands.

To install locally, package the extension with VSCE (install the VSCE tool separately) and install the generated VSIX from the Extensions view. Ensure LUMA is installed and on PATH, or set `luma.executable` to its executable path.

Commands: LUMA: Run File, Format Document, Check Project, Restart Language Server and Debug File. Debug File launches the terminal debugger; VS Code breakpoint UI/DAP integration is not implemented yet.