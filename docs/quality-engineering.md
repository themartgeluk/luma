# Reliability and quality engineering

## Test layers

- Unit: lexer, parser, AST, runtime primitives, utilities and diagnostics.
- Integration: modules, package resolution, server/web routing, persistence and framework lifecycle.
- End-to-end: real CLI invocation, project builds and runnable examples. The real-project smoke tests execute a file transformation, the database-backed REST API example, and the top-down game update loop headlessly.
- Compiler: IR lowering, native build, debug/release execution and interpreter parity for the supported subset.
- Platform: a focused core suite on Linux, macOS and Windows; UI and full framework coverage remains Linux CI for now.

Run the full suite with:

```sh
python -m unittest discover -s tests -v
```

Run deterministic fuzz smoke tests with:

```sh
python -m unittest discover -s tests -p test_fuzz.py -v
```

The fuzz tests use fixed seeds and bounded input lengths so failures are reproducible. They exercise lexer/parser rejection paths, generated AST-to-IR/native-lowering/runtime cases, package path validation and JSON parsing. They are not coverage-guided fuzzing and do not yet target module resolution, archive parsing, or Phase 14's type checker on its separate draft branch.

## Compatibility

`tests/test_compatibility.py` compares interpreter output with native debug and release executables for the scalar subset accepted by the current C backend. Collections, modules, objects, UI, web, game and higher-level runtime APIs are not claimed to be cross-backend compatible. The native backend deliberately rejects unsupported IR.

## Benchmarks and resources

Existing compiler benchmarks provide a baseline for native scalar compilation. No evidence currently supports a claim of comprehensive memory-leak freedom, bounded application memory, or cross-platform performance parity. Optimize only after recording a reproducible baseline and preserving semantics.

## CI

The full regression and GUI checks run on Ubuntu. A focused core compatibility suite runs on Ubuntu 24.04, macOS and Windows with Python 3.11 and 3.12. This is a practical first platform matrix, not a claim that every framework is supported on all three systems.
