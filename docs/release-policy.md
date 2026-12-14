# LUMA release and compatibility policy

## Release classification

LUMA's overall release status is **Experimental**. The project contains useful working components, but its interpreter, native compiler, app/web/game frameworks and package ecosystem do not yet meet a whole-project stable-release bar.

Component status must be stated separately:

- **Experimental:** APIs and behavior may change; native support and security boundaries may be incomplete.
- **Alpha:** the component has documented behavior, repeatable tests, migration notes for known changes, and no known release-blocking defects in its supported scope.
- **Beta:** public APIs are feature-complete for the announced scope, compatibility tests run in CI on supported platforms, security review and upgrade guidance exist, and unresolved issues are explicitly bounded.
- **Stable:** semantic compatibility policy is in force, supported platforms are continuously tested, security response and release processes are operational, and no critical known defects remain.

A component cannot be called Stable solely because its tests pass. Tests are evidence for the declared scope, not proof of completeness or security.

## Versioning

LUMA uses semantic-version-shaped version numbers. Until a component is Stable, minor releases may still introduce documented breaking changes. Stable components must follow:
- MAJOR: incompatible language, runtime, CLI or public API changes.
- MINOR: backward-compatible functionality.
- PATCH: backward-compatible fixes.

Package manifests should state their minimum required LUMA version. Lockfiles pin exact resolved package versions. The current package ecosystem does not yet enforce a formal runtime ABI compatibility range.

## Deprecation and migration

1. Mark a public feature as deprecated in documentation and diagnostics before removal where practical.
2. Keep a deprecated feature working for at least one minor release unless it creates a security issue.
3. Document the replacement and provide a before/after migration example.
4. Record unavoidable breaking changes in release notes.
5. Do not claim compatibility for interpreter features that the native backend rejects.

## Feature support labels

Documentation should identify support as Interpreter, Native, Tooling, or Design-only. Unsupported native combinations must fail explicitly. Experimental language branches and draft PRs do not change the release classification of the default branch.
