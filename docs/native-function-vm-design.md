# Native function execution design

Status: Phase 19 implementation in progress. The VM call-frame opcodes, frame-local storage, compiler emission for top-level named functions, direct calls, returns, and recursion are now present on this branch. Cross-platform CI is running; the design and validation contract below remains the acceptance checklist.

## Goal

Bring ordinary named LUMA functions into the standalone C11 VM without routing execution through Python. The first supported slice is deliberately bounded:

- top-level named function declarations;
- positional parameters with required arguments;
- local variables and block scopes;
- direct calls by function name, including self-recursion and mutual recursion;
- explicit and implicit returns;
- loops and conditionals inside functions;
- calls to already-registered native plugin functions remain supported.

The first slice does not include closures, nested function declarations, function values/first-class callbacks, default or named arguments, imports, or dynamic module loading. The compiler must reject those cases clearly instead of emitting approximate behavior.

## Execution model

### Bytecode layout

The generated program has a main instruction region followed by function bodies. Main ends with HALT, so function bodies are not entered during top-level execution. Each function call instruction is patched to the function body's verified entry instruction after code generation.

The initial implementation uses direct statically resolved calls. A function identifier is not emitted as a runtime value; it is only valid as the callee of a direct call in this phase. The compiler currently rejects default parameters, nested declarations, and function values.

### Call frames

Each VM frame contains:

- the caller's return instruction pointer;
- the stack base at which the call's arguments begin;
- the supplied argument count;
- a fresh locals object;
- per-invocation loop counters.

The VM has a fixed, documented maximum frame depth. Exceeding it returns a normal LUMA runtime error with the call-site source line; it must never overflow the C call stack. Recursive LUMA calls are interpreted by the VM's own frame stack, not C recursion.

The argument values remain on the VM operand stack until the callee prologue has copied them into its locals object. After binding, the operand stack is reset to the call's argument base. A return restores that base and pushes exactly one result (nil for a bare or implicit return).

### Variables and scope

Top-level variables remain in the VM globals object. Function parameters and declarations use the current frame's locals object. The compiler assigns unique internal names to lexical declarations, preserving shadowing across nested blocks without requiring a second runtime scope chain in the first implementation.

A function may resolve top-level declarations that are statically visible at its declaration site. A function must not accidentally resolve another invocation's locals. Nested function declarations and lexical closures are explicitly outside this phase.

### Return and control flow

Return is valid only inside a function. The compiler emits a value-return or nil-return instruction. Every function receives an implicit nil return at its end. Return must unwind only the current VM frame; it must not terminate the whole program.

Break and continue remain scoped to the current function's active loop. Each frame owns its own loop counters so recursive calls cannot corrupt a caller's loop safety accounting.

### Garbage collection

The VM operand stack is already rooted. Every live frame's locals object must also be registered as a GC root for the frame's lifetime and removed exactly once when the frame returns or execution fails. Argument values remain rooted on the operand stack until copied. Tests must force collection while nested and recursive calls are active and verify that strings, lists, and objects remain valid.

## Required validation

The native compiler is not considered function-capable until tests demonstrate all of the following against the Python interpreter:

1. zero-, one-, and multiple-parameter calls;
2. local variable definition, assignment, and shadowing;
3. explicit value return, bare return, and implicit nil return;
4. nested conditionals and loops;
5. self-recursion and mutual recursion;
6. independent locals and loop counters across recursive frames;
7. too few/too many arguments and invalid return placement fail with source-aware diagnostics;
8. bounded call depth fails safely;
9. GC during nested calls preserves live values;
10. plugin calls still work from inside user-defined functions;
11. debug and release builds behave identically;
12. existing interpreter/native parity and malformed-bytecode tests remain green on Linux, Windows, and macOS.

The native compiler must continue to fail closed for unsupported syntax. A passing unit test for bytecode construction alone is not sufficient: the generated standalone executable must be exercised end-to-end.
