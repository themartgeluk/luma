# Native memory management

The standalone native backend uses the shared C11 heap runtime in `native/runtime/luma_runtime.c`. It is not a scalar-only backend and does not rely on C automatic storage for all LUMA values.

## Ownership model

- `LumaRuntime` owns managed strings, lists, objects and function/closure objects.
- `LumaValue` is a tagged value. Managed values refer to runtime-owned heap objects; copying a `LumaValue` does not transfer or duplicate object ownership.
- The runtime uses a tracing mark/sweep collector. The runtime root stack stores addresses of live `LumaValue` slots; callers must keep rooted slots at stable addresses until they pop the corresponding roots.
- The VM roots its operand-stack slots and globals for the duration of execution. Active function frames root their lexical environments. Function objects trace into their captured closure environment.
- `luma_call` copies native callback arguments into temporary rooted slots for the full callback. A builtin or host callback must root any local managed value that needs to survive across a later allocation after the callback's argument roots no longer protect it.
- Allocating helpers that temporarily hold multiple managed values must root all inputs and intermediate results before invoking an operation that can allocate or collect.
- Runtime shutdown clears roots, collects managed objects, then releases runtime-owned plugin metadata and storage.

## Public API boundaries

Allocation helpers check object-size, list/map-capacity, root-count and native-call argument arithmetic before allocating. Managed string APIs expose both UTF-8 code-point length and byte length; numeric conversion rejects embedded NUL bytes rather than accepting a parsed prefix. GC threshold growth saturates instead of overflowing. Regression tests exercise oversized string requests, oversized native-call argument counts and embedded-NUL numeric strings.

The VM must not inspect `LumaRuntime` or `LumaObject` private layouts. It uses the public runtime API in `luma_runtime.h`. Native standard-library callbacks are in `luma_stdlib.c` and use the public value/list/object/string/root APIs plus the `LumaNativeFn` callback contract.

The Phase 13 ABI v1 runtime branch is separate historical work. The Phase 22/23 chain uses ABI v2, which adds plugin-function and managed LUMA function values. ABI v1 and ABI v2 are not declared binary-compatible; embedding hosts must compile against the matching headers and runtime.

## Safety limits and caveats

- The VM operand stack is bounded at 4096 values and LUMA call frames at 256.
- The runtime's native callback call depth is separately bounded.
- The bytecode verifier performs structural opcode/operand and reachable stack-depth checks. It is not a value-type verifier and does not prove arbitrary host callback behavior safe.
- Native plugin callbacks execute in the host process. Capability checks are cooperative host policy, not an OS sandbox.
- A successful test suite or sanitizer run is evidence, not proof, of memory safety. Continue testing allocation failures, collection during nested calls, mutation, closure retention and error cleanup under ASan/UBSan and supported platforms.
