# CLI, debugging and platforms

- `luma game init [path]`: create a starter project.
- `luma game dev [path]`: run with development-oriented runtime errors (hot reload is not implemented).
- `luma game run [path]`: run normally.
- `luma game build [path]`: copy project source and assets to `dist/`; this is a source bundle, not a native executable or installer.

Linux is the intended and CI-covered environment when Tkinter is installed. Windows and macOS use the same Tkinter backend in principle but have not been verified by this project CI. Android and iOS are unsupported. The mock backend runs headlessly on Python 3.10+ and is used by tests. No performance benchmark is published for this initial engine.
