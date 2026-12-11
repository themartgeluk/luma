# Phase 22 — Function values and closures

Status: native function values, nested lexical closures, and an initial structural bytecode verifier are implemented on `phase-22-function-values-closures`, based on Phase 21. The last completed full run passed Linux and Windows on Python 3.11 and 3.12; macOS jobs were cancelled. The verifier changes are newer than that run and still require CI validation.

## Goal

Make functions ordinary LUMA values while preserving lexical scope and predictable lifetime semantics. A function may be stored in a variable, passed as an argument, returned from another function, and invoked through any callable expression. A closure retains the lexical bindings visible where it was created, including later mutations to those bindings.

## Language contract

Examples of intended behavior:

```luma
function make_counter(start)
    let value = start
    function next()
        set value += 1
        return value
    end
    return next
end

let counter = make_counter(40)
say counter() // 41
say counter() // 42

function apply(operation, value)
    return operation(value)
end

function double(value)
    return value * 2
end

let transform = double
say apply(transform, 21) // 42
```

The exact syntax must follow the existing parser conventions; examples are illustrative.

## Required semantics

- Top-level and nested named function declarations evaluate to function values.
- Function values can be assigned to mutable variables and stored in lists/objects.
- Functions can be passed as arguments and returned from functions.
- Calls evaluate the callee expression once, then evaluate arguments left-to-right.
- Closures capture lexical environments, not snapshots of variable values.
- Captured mutable bindings remain shared by all closures referring to the same binding.
- Each function call gets a fresh local environment.
- Recursive and mutually recursive nested functions work where declarations are in scope.
- Arity errors remain deterministic and source-mapped.
- Existing native plugin functions remain callable through the same call path.
- Unsupported function constructs must fail closed in the native compiler.

## Architecture

### Interpreter

The existing interpreter already represents named functions as `LumaFunction(declaration, closure)`. Phase 22 must add focused tests to lock down assignment, argument passing, return values, nested closures, shared captured mutation, recursion, and lexical shadowing. Avoid changing interpreter behavior unless tests reveal a concrete inconsistency.

### Native runtime

Add a GC-managed function value that stores:
- bytecode entry point;
- minimum/maximum arity metadata;
- a reference to its captured lexical environment.

The garbage collector must trace the captured environment from function objects. Runtime APIs must validate function values and expose their metadata without exposing internal object layout.

### Native VM

Replace compile-time-only direct function dispatch with runtime function values and a unified callable path. Represent lexical environments as GC-managed parent-linked environments:
- global environment is the root;
- each function call creates a child environment whose parent is the function's captured environment;
- nested function creation captures the current environment;
- local loads resolve through the lexical parent chain;
- assignment updates the nearest existing binding;
- declarations create bindings in the current environment.

Call frames retain their own instruction return position, argument range, and environment root. Keep bounded call depth and stack limits.

### Compiler

- Lower nested declarations into bytecode function bodies.
- Emit closure creation when a declaration executes, rather than treating all functions as static global symbols.
- Emit general function-value calls for all callee expressions.
- Preserve direct-call optimizations only if they are semantically identical and covered by parity tests.
- Reject unsupported default arguments, closures over unsupported constructs, or bytecode layouts explicitly rather than generating incorrect programs.

## Safety and correctness requirements

- Captured environments must be GC-rooted for the entire lifetime of reachable closures.
- Returned closures must remain valid after the creating function returns.
- Cycles between environments and closures must be collectible when unreachable.
- Calls must enforce the VM frame limit and argument count before mutating frame state.
- Error paths must restore stack, frame, and root counts.
- No arbitrary native library loading is introduced by this phase.
- Plugin capabilities and host-process trust remain separate concerns; closures do not create a sandbox.

## Acceptance tests

1. Assign a top-level function to a variable and call it.
2. Pass a function as an argument and call the parameter.
3. Return a function from a function.
4. Capture a local value and use it after the outer call returns.
5. Mutate a captured variable and observe the updated value on subsequent calls.
6. Create two closures sharing one captured binding.
7. Create two closures from separate calls and verify environment isolation.
8. Exercise nested recursion and mutual recursion.
9. Verify lexical shadowing and nearest-binding assignment.
10. Store function values in lists and objects and retrieve/call them.
11. Verify deterministic arity and non-callable errors.
12. Verify interpreter/native parity for every supported construct.
13. Exercise GC while closures remain reachable and after they become unreachable.
14. Preserve call-depth, stack, and malformed-bytecode protections.
15. Run the full cross-platform quality matrix.

## Current implementation boundary

Implemented in the current branch:

- GC-managed native function values store bytecode entry, exact arity, and a captured lexical environment.
- The collector traces from reachable function values into their captured environments.
- The VM uses one callable path for LUMA function values and existing native/plugin callables.
- Top-level functions and nested functions are emitted as runtime function values.
- Function values can be assigned, passed as arguments, returned, stored in lists/objects, and called indirectly.
- Nested functions capture parent-linked lexical environments. Local reads traverse parents; assignment updates the nearest existing binding.
- Nested declarations are predeclared within their lexical block so sibling closures can refer to each other.
- Native regression tests cover returned counters, independent closure instances, shared mutable captures, nested mutual recursion, functions in collections, non-callable errors, and interpreter parity.
- Native runtime tests verify that reachable function values retain their environment through collection and that unreachable function/environment objects are collectible.
- Native VM tests verify that root-stack depth returns to its pre-execution baseline after a successful nested function call and after a runtime error raised two nested function frames deep.
- Runtime function construction validates that the captured value is a lexical environment.
- A public native bytecode verification API rejects unknown opcodes, missing operands, invalid jumps, out-of-range loop slots, malformed function entries/prologues, invalid arities, and streams without a halt before execution begins.
- A control-flow worklist checks reachable stack effects, rejects operand underflow, enforces the VM stack limit, and rejects control-flow merges with inconsistent stack depths. It analyzes the main body and declared function bodies independently; it is not a value-type verifier or a proof over arbitrary dynamic call behavior.
- Native runtime tests cover malformed opcode, jump, function-entry, function-prologue, and text operands; reachable underflow; inconsistent branch merges; a valid balanced branch with an empty-string literal; and 2,000 deterministic malformed-bytecode smoke-fuzz samples.
- Verifier workspace allocation checks multiplication overflow before allocating analysis arrays.

Still pending:

- Expand malformed-bytecode fuzzing with sanitizers and property-based generators, and strengthen coverage for unusual function/control-flow layouts.
- Broader native/interpreter parity for advanced function semantics, including default and named arguments, which remain unsupported by the native backend.
- Complete CI coverage on macOS for the current phase.
- Run CI against the new stack-flow verifier before treating it as validated.

The Python interpreter's nested closure behavior is tested separately as a language reference; the native compiler now implements the tested nested-closure subset rather than merely documenting it.

## Explicit non-goals

This phase does not add async/await, generators, dynamic native library loading, reflection, unrestricted eval, or a plugin sandbox. Those require separate designs and security reviews.
