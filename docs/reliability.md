# LUMA reliability and release policy

This document records the current engineering contract. It deliberately distinguishes
implemented behavior from planned work.

## Current release classification

**Overall language: Experimental.** The interpreter and selected tools have regression
coverage, but the native compiler supports only a scalar subset, the C11 runtime is not
connected to generated programs, and several ecosystem components have not been verified
on every supported operating system.

Component status must be stated independently:

| Component | Current classification | Boundary |
|---|---|---|
| Python interpreter | Alpha | Main execution path; language feature support is broader than native compilation. |
| Native compiler | Experimental | Scalar C11 subset only; unsupported AST/IR is rejected. |
| C11 runtime foundation | Experimental | Standalone library; not the interpreter's or compiler's runtime ABI. |
| LPM | Alpha | Archive validation and integrity checks exist; package source is still executable code when imported. |
| LUMA Server / Web | Experimental | Framework coverage does not imply production security certification. |
| LUMA UI / Studio | Alpha | Desktop-oriented; platform support and packaging have documented limits. |
| LUMA Engine | Experimental | 2D framework; audio, gamepad, collision response and mobile renderers are not implemented. |

## CI contract

The cross-platform workflow tests the core language, compiler, module resolver, package
manager, compatibility contract and bounded malformed-input suite on Ubuntu, macOS and
Windows with Python 3.11 and 3.12. Native compiler checks are skipped by the compatibility
test when no C compiler is available.

The Linux full-suite job additionally exercises optional Studio/UI dependencies and the
existing end-to-end CLI smoke checks. A green core matrix does not claim that every
framework is supported on every operating system.

A release candidate must have all required workflow jobs green. Failed, skipped or
unavailable required checks must not be described as a successful stable release.

## Compatibility contract

- Interpreter behavior is the reference behavior for language constructs it implements.
- Native compilation is supported only for the subset accepted by the native backend.
  Unsupported constructs must fail with a diagnostic; they must never be silently
  approximated or produce a misleading executable.
- Debug and release native builds must agree on observable output for the supported subset.
- Public syntax, CLI commands, standard-library names and package metadata are compatibility
  surfaces. Breaking changes require a migration note and a versioning decision.
- Experimental APIs may change; alpha APIs should avoid gratuitous breaking changes.
  Stable APIs require an explicit compatibility commitment and dedicated tests.

## Versioning and deprecation

LUMA uses semantic versioning for published package/runtime releases:

- **MAJOR:** incompatible changes to stable language, CLI, runtime or package interfaces.
- **MINOR:** backward-compatible features and additions.
- **PATCH:** backward-compatible fixes and security updates.

Before removing an established public interface, document the replacement, mark the old
interface deprecated, provide a migration example, and retain it for at least one minor
release where technically practical. Experimental interfaces are exempt only when their
status and change are clearly documented.

## Security boundaries

- Never execute package installation scripts as part of dependency installation.
- Verify package archive hashes before extraction; reject traversal, links, special files,
  duplicate paths, excessive entry counts and excessive expanded size.
- Treat imported third-party LUMA source as executable code. Hashes establish integrity,
  not trustworthiness.
- Keep registry credentials in environment variables or an external secret store; never
  commit credentials or include them in diagnostics.
- Framework authentication, authorization, CSRF, routing and database behavior require
  separate threat modelling and tests before production use.
- The current language runtime is not a sandbox for hostile programs. Do not run untrusted
  LUMA source with access to sensitive files, credentials or network resources.

## Fuzzing and resource limits

The deterministic malformed-input tests use fixed seeds and bounded input lengths so a
failure can be reproduced. They are smoke tests, not coverage-guided fuzzing and not a
proof of parser or runtime safety. New findings should be minimized to a small input and
retained as regression tests.

Runtime iteration limits and package archive limits are defensive guardrails, not a
complete resource-isolation system. Native compiler and framework workloads still need
process-level resource controls when handling untrusted inputs.

## Release gates

- **Experimental:** APIs and behavior may change; basic smoke tests exist.
- **Alpha:** documented feature boundaries, repeatable tests, actionable diagnostics and
  CI on the primary development platform.
- **Beta:** broad compatibility suite, security review, cross-platform CI, regression
  corpus, representative real projects and no known release-blocking defects.
- **Stable:** all supported platforms pass required CI; stable API/versioning policy is
  enforced; security and compatibility reviews are complete; installation, upgrade and
  rollback are documented; release artifacts are reproducible; critical components have
  maintained regression and performance baselines.

LUMA does not qualify as stable until the interpreter, native toolchain, package manager
and advertised production-facing frameworks meet their respective gates. A component may
remain experimental after the overall project advances.
