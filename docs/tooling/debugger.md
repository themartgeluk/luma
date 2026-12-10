# Debugger

Run `luma debug path/to/file.luma`. The interpreter invokes a trace hook before executing each statement; the debugger pauses execution at actual statement boundaries, not by adding print statements.

Commands at the prompt:
- `break N`: add a source-line breakpoint.
- `continue`: resume until the next breakpoint.
- `step`: stop at the next executed statement (including called functions).
- `next`: step over calls by staying at the current function depth.
- `out`: stop after leaving the current function depth.
- `vars`: inspect current-scope bindings.
- `stack`: inspect current function depth.
- `quit`: stop debugging.

This is an interactive terminal debugger, not yet a Debug Adapter Protocol (DAP) server. Exception inspection, external pause requests and a full call-stack frame model are not yet provided.