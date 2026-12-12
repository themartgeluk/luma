# Supported distribution platforms

These Phase 24 targets have passed the packaging and isolated installation workflow on the current branch head (`4054166f3c87a2aabc4df532d4af180ea77c6d66`, CI run [48951949520](https://github.com/themartgeluk/luma/actions/runs/48951949520)).

| Target | Package | Status |
|---|---|---|
| Windows 2022 x64 | Inno Setup EXE + ZIP fallback | **CI verified** |
| macOS 15 Apple Silicon (arm64) | TAR.GZ + shell installer | **CI verified** |
| Ubuntu 24.04 x86_64 | TAR.GZ + shell installer | **CI verified** |
| Windows ARM64 | None | Not built |
| macOS Intel x86_64 | None | Not built |
| Linux ARM64 / other distributions | None | Not built |

The Windows workflow builds the actual Inno Setup executable and exercises junction rejection, install, upgrade, repair, PATH and file-association cleanup, and native uninstall. The macOS and Ubuntu workflows exercise portable package creation, native compiler smoke tests, install/upgrade/repair/uninstall, custom paths containing spaces and apostrophes, and rollback after an injected activation failure.

CI verification applies to the Phase 24 packaging and install lifecycle on the listed runner images. It does not imply signing/notarization, support for other OS releases or CPU architectures, or completion of all predecessor-branch integration work.

The native C runtime uses C11 and the compiler currently invokes a host C compiler. Ordinary LUMA source execution from the portable package does not require a separately installed Python runtime; `luma build` still requires a host C compiler.

Android and iOS are not supported desktop/CLI distribution targets.
