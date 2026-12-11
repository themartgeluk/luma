# Phase 22 — Function values and closures

Status: partial implementation on `phase-22-function-values-closures`, based on Phase 21. Native top-level function values and GC-managed closure references are implemented; nested function declarations and native lexical capture of outer locals remain unsupported and must fail closed.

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

- GC-managed native function values with bytecode entry, exact arity, and a captured environment reference.
- Garbage-collector tracing from function values into their captured environment.
- A generic native VM call path for LUMA function values and existing native/plugin callables.
- Top-level function values can be assigned, passed as arguments, returned, and stored/retrieved in lists and objects.
- Native runtime tests verify that a reachable function retains its environment and that both become collectible after the function reference is released.
- Runtime function construction rejects a non-environment closure object.

Still pending:

- Nested function declarations and closures over outer local variables.
- Shared mutable captures, independent closure instances, and nested mutual recursion in the native backend.
- A native bytecode verifier and stronger validation of malformed function-entry metadata.
- Complete CI coverage on macOS for the current phase.

The Python interpreter's nested closure behavior is tested separately; it must not be mistaken for native compiler support. The native compiler currently rejects nested declarations rather than emitting incomplete code.

## Explicit non-goals

This phase does not add async/await, generators, dynamic native library loading, reflection, unrestricted eval, or a plugin sandbox. Those require separate designs and security reviews.
