# Memory management

The interpreter uses Python-managed object lifetimes. The current C scalar backend uses C automatic storage and static literals.

The new native runtime foundation in `native/runtime/` uses a non-moving, stop-the-world mark-and-sweep collector. Managed heap objects include strings, lists and objects. The runtime exposes an explicit root stack: native code must register the address of every live `LumaValue` slot that must survive a collection. The collector traces list elements and object properties recursively, so reference cycles are collectible.

The VM must root its operand stack, globals, active frame locals, temporary arguments and module cache before it can safely allocate. Forgetting a root can make a still-needed object collectible; this is a runtime integration invariant, not optional bookkeeping.

The runtime exposes managed heap byte and object counters. It currently has no finalizers, weak references, incremental/concurrent collection, thread safety or pause-time guarantee. This is a foundation for the VM, not yet the memory manager used by existing compiled LUMA programs.
