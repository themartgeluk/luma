# Memory management

The current native scalar subset uses C automatic storage for local scalar variables and static string literals embedded in the executable. There are no heap-allocated LUMA lists, objects, closures or function values in this subset, so no reference counting or garbage collector is needed yet.

This is not a claim that C stack allocation is the final LUMA memory model. When heap-backed collections and closures are introduced, the compiler/runtime must define ownership and lifetime semantics before enabling them. A tracing collector or carefully audited reference-counted object runtime are candidates; the interpreter's Python-managed object lifetime remains unchanged.
