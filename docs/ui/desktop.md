# Desktop applications

The current renderer uses Tkinter/ttk, a mature Python standard-library binding to Tcl/Tk. LUMA expressions create framework descriptors; the renderer maps those descriptors to actual native desktop widgets. LUMA functions remain the event handlers.

Desktop integrations include a top-level window, resizable dimensions, minimum dimensions, app icon loading, file open/save dialogs, clipboard access, keyboard shortcuts attached to buttons, and modal information/error dialogs. Persistent app data is available through storage("file.json"), which reads and writes JSON inside the project's data/ directory with atomic replacement and path traversal protection.

The initial release currently creates one top-level application window. Native system notification APIs, a full OS menu bar API, multi-window lifecycle management and platform-specific installers are not yet implemented. notify(title, message) currently displays a modal information dialog; it is not an OS notification.
