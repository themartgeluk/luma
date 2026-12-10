# Native targets

The compiler emits portable C11 and invokes a compiler available on the build host. It therefore targets the host ABI and executable format only.

| Host | Status |
| --- | --- |
| Linux x86-64 | Host compilation possible with GCC/Clang; automated matrix validation pending |
| Windows x86-64 | Requires compatible C toolchain; automated matrix validation pending |
| macOS ARM64 | Requires Apple Clang; automated matrix validation pending |
| macOS x86-64 | Requires Apple Clang; automated matrix validation pending |

No cross-compilation is implemented. A platform is not declared supported until its generated executable has been built and run in CI on that platform.
