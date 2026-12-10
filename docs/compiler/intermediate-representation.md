# Intermediate representation

`src/luma/ir.py` lowers parser nodes into an IR independent of token and AST node classes. Each IR operation has an opcode, argument tuple, child operations, and source line/column. The module carries its logical name and source filename.

Expression operations include literal, load, unary, binary, list, object, call, property and index. Statement operations include define, const, assign, print, branch, while, repeat, break, continue, function, return, import and export. Representing unsupported operations is useful: the native backend can issue a precise diagnostic rather than silently dropping behavior.

The initial lowering is tree-shaped rather than SSA or basic-block form. Explicit control-flow graph construction, typed SSA values and phi nodes are future work.
