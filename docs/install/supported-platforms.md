# Supported distribution platforms

These are the targets configured for Phase 24 packaging. A target becomes verified only after its packaging and isolated installation workflow succeeds.

| Target | Package | Status |
|---|---|---|
| Windows x64 | Inno Setup EXE + ZIP fallback | CI validation pending |
| macOS 15 Apple Silicon (arm64) | TAR.GZ + shell installer | CI validation pending |
| Ubuntu 24.04 x86_64 | TAR.GZ + shell installer | CI validation pending |
| Windows ARM64 | None | Not built |
| macOS Intel x86_64 | None | Not built |
| Linux ARM64 / other distributions | None | Not built |

The native C runtime uses C11 and the compiler currently invokes a host C compiler. The supported distribution targets are not a claim that every target has passed all predecessor native-runtime tests. Phase 23's recorded macOS matrix remained unverified at the time Phase 24 began.

Android and iOS are not supported desktop/CLI distribution targets.
