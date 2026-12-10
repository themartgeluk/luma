# Native compiler architecture (0.7)

LUMA keeps its tree-walking interpreter as the compatibility backend. Native compilation is an additional, explicitly narrower backend.

Pipeline: lexer -> parser -> AST -> source-independent IR -> conservative IR optimization -> C11 emission -> host C compiler -> executable. The frontend is shared with the interpreter; there is no second parser or parallel grammar. The C backend rejects unsupported operations before invoking the host compiler.

The current native profile supports numeric, boolean, string and nil literals; scalar bindings and assignment; arithmetic (except remainder), comparisons and logical operators; output; if/otherwise; while/repeat; break and continue. User functions, closures, modules, collection values, standard-library calls, interpolation and LUMA Web are not yet native-compatible. Use `luma run file.luma` for the full interpreter feature set.
