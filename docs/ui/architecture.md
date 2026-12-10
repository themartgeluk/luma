# LUMA UI architecture

The UI framework is split into four layers:

1. LUMA language frontend and interpreter (unchanged).
2. Native bridge: UIRuntime installs component constructors, state and storage as NativeFunction values in the interpreter's global environment.
3. Declarative model: Component, WindowSpec and State descriptors are independent of Tk.
4. Renderer: TkRenderer maps descriptors to ttk/Tk widgets; MockRenderer supports deterministic headless tests.

This architecture keeps LUMA business logic in LUMA and makes a future platform renderer possible without changing the source language. The initial renderer is intentionally not tied to Phase 7's restricted C native compiler.

The mock renderer is not a GUI and exists only for tests. The Tk renderer is the only implemented graphical backend in this release.
