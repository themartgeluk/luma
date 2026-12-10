# Building and packaging

`luma app build` copies the manifest, LUMA source, assets and data into a versioned source bundle under dist/. `luma app package` creates a ZIP of that bundle.

These are portable source distributions, not standalone executables or native installers. The destination machine needs a compatible LUMA installation, Python and Tk/Tcl. A frozen app backend (such as PyInstaller) and platform-specific installers are future work. The native scalar compiler from Phase 7 is not used to compile UI programs because its current subset cannot compile the UI runtime or function/event model.
