# Native targets

The compiler emits portable C11 and invokes a compiler available on the build host. It targets the host ABI and executable format only; cross-compilation is not implemented.

| Host | Status |
| --- | --- |
| Linux x86-64 | CI verified on Ubuntu 24.04 with Python 3.11 and 3.12, including native C runtime, compiler and compatibility tests (Phase 23 run 48808758785) |
| Windows x86-64 | CI verified with MinGW GCC on Python 3.11 and 3.12, including native C runtime, compiler and compatibility tests (Phase 23 run 48808758785) |
| macOS | Pending; the Phase 23 macOS Python 3.11/3.12 jobs remain queued, and Phase 22's last complete run had both macOS jobs cancelled |

A platform is not declared CI-verified until its generated executable has been built and run in CI on that platform. A queued or cancelled job is not a pass.
