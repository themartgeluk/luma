# Native collection and string execution design

Status: Phase 21 implementation is on `phase-21-native-stdlib`, based on `phase-20-native-collections`. The native VM/compiler support list and object construction, property access, indexed reads/writes, string/list concatenation, Unicode-aware string indexing, and string/list length. The latest CI run has passed on Linux and Windows with Python 3.11/3.12 and macOS with Python 3.11; macOS with Python 3.12 is still queued.

## Supported native operations

- List literals, including nested list values.
- Object literals with string keys.
- List reads and writes with integer indexes.
- Python-compatible negative list indexes.
- List `.length`.
- String `.length`, measured in Unicode code points.
- String indexing with positive and negative integer indexes.
- String concatenation with `+`.
- List concatenation with `+`, producing a new list without mutating either input.
- Object property reads/writes using dot syntax.
- Object reads/writes using string-key index syntax.
- Collections stored in globals and function-local variables.
- Collections returned from functions and nested inside other collections.

The implementation uses the C runtime's GC-managed values. Values that may be needed after an allocation are rooted across collection, concatenation, and string-index operations. Function-local collections remain reachable through the frame's rooted locals object.

## Runtime validation

- List and string indexes must be finite integer numbers; booleans and fractional values are rejected.
- Negative indexes count backward from the end.
- Out-of-range indexes produce a LUMA runtime error.
- Object index keys must be strings.
- Missing object keys and unsupported indexed value types produce runtime errors.
- List/object literals preserve left-to-right evaluation order.
- String indexing returns one UTF-8 code point, not one byte.
- String length counts UTF-8 leading bytes and therefore assumes strings contain valid UTF-8. Full Unicode grapheme-cluster segmentation is not provided.

## Deliberate limitations

This slice does not yet add slices, tuple values, iterators, or general collection generics. Convenience methods such as `append` and `pop` are not part of the native VM contract yet. The compiler must fail closed for unsupported operations rather than silently approximating them.

## Acceptance coverage

The generated standalone executable is tested for:
1. list and object literal construction;
2. nested collection construction;
3. positive and negative list indexing;
4. list element mutation;
5. positive and negative Unicode string indexing;
6. string and list concatenation;
7. string and list length;
8. object dot-property and string-key access;
9. object property and key mutation;
10. per-call isolation for local collections;
11. bounds/type errors;
12. Python interpreter/native output parity for the supported subset;
13. native C11 builds and regression suites on supported CI platforms.
