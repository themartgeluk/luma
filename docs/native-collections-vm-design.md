# Native collection execution design

Status: Phase 21 implementation in progress on `phase-20-native-collections`. The native VM/compiler execute list/object construction, property access, indexed reads/writes, string/list concatenation, Unicode-aware string indexing, and string/list length.n `phase-20-native-collections`. The native VM/compiler now emit and execute list/object construction, property access, indexed reads, and indexed writes. Cross-platform validation is pending.

## Supported native collection operations

- List literals, including nested list values.
- Object literals with string keys.
- List reads and writes with integer indexes.
- Python-compatible negative list indexes.
- List `.length`.
- String `.length` measured in Unicode code points.
- String indexing with positive and negative integer indexes.
- String concatenation with `+`.
- List concatenation with `+`, producing a new list.
- Object property reads/writes using dot syntax.
- Object reads/writes using string-key index syntax.
- Collections stored in globals and function-local variables.
- Collections returned from functions and nested inside other collections.

The implementation uses the existing C runtime's GC-managed `LUMA_LIST` and `LUMA_OBJECT` values. Collection references on the operand stack remain GC roots while mutations may allocate. Function-local collections remain reachable through the frame's rooted locals object.

## Runtime validation

- List indexes must be finite integer numbers; booleans and fractional values are rejected.
- Negative indexes count backward from the end.
- Out-of-range indexes produce a LUMA runtime error.
- Object index keys must be strings.
- Missing object keys and unsupported indexed value types produce runtime errors.
- Property writes require a mutable runtime object.
- List/object literals preserve left-to-right evaluation order.

## Deliberate limitations

This slice does not yet add string indexing, list concatenation, list convenience methods such as `append`/ `pop`, slices, tuple values, iterators, or general collection generics. The native VM must not pretend those features are available. They remain interpreter-only until separately implemented and tested.

## Acceptance tests

The generated standalone executable must demonstrate:
1. list and object literal construction;
2. nested collection construction;
3. positive and negative list indexing;
4. list element mutation;
5. string/list concatenation and Unicode-aware string indexing;
5. object dot-property and string-key access;
6. object property and key mutation;
7. per-call isolation for local collections;
8. bounds/type errors;
9. Python interpreter/native output parity for the supported subset;
10. Linux, Windows, and macOS native C11 builds.
