# Optimization

Debug builds preserve straightforward generated control flow and use `-O0 -g`. Release builds apply conservative IR constant folding and invoke the C compiler with `-O2 -DNDEBUG`. Constant folding handles numeric arithmetic, literal comparisons and literal boolean operations when evaluation is safe. Division-by-zero and invalid operations are not folded.

The IR pass truncates statements after unconditional return/break/continue within a block. It does not yet implement general data-flow constant propagation, CFG dead-block elimination or inlining. The native backend never performs an optimization that changes evaluation of a non-literal expression.
