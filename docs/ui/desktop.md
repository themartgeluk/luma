# Desktop applications

The current renderer uses Tkinter/ttk, a mature Python standard-library binding to Tcl/Tk. LUMA expressions create framework descriptors; the renderer maps those descriptors to native desktop widgets. LUMA functions remain the event handlers.

Implemented desktop integrations include a top-level window, resizable dimensions, minimum dimensions, app icon loading, a menu bar with LUMA menu callbacks, modal dialogs, file open/save dialogs, clipboard access, keyboard shortcuts attached to buttons, and JSON-backed local app data. Persistent data is stored under the project's data/ directory with atomic replacement and path traversal protection.

The initial release currently creates one top-level application window. Native OS notification APIs and multi-window lifecycle management are not implemented. notify(title, message) displays a modal information dialog; it is not an OS notification. Tk uses the host platform's ttk theme; custom design-token themes are not yet available.
