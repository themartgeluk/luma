# LUMA plugin ecosystem foundations

Phase 16 establishes metadata conventions only. It does not implement plugin loading, lifecycle hooks, runtime registration or a plugin marketplace.

## Three distinct extension types

- Packages are reusable LUMA modules installed by LPM and imported by LUMA programs. They do not gain privileged runtime access merely by being installed.
- Plugins are host-integrated extensions that may register capabilities with the runtime, compiler, IDE or developer tools. They require a separate host API and lifecycle policy.
- Native extensions are compiled modules loaded through a versioned native ABI. They require explicit compatibility, memory ownership and permission contracts.

## Proposed plugin manifest

A future plugin package may declare a separate [plugin] table:

~~~toml
[project]
name = "editor-color-tools"
version = "0.1.0"
description = "Color tools for LUMA"

[plugin]
api-version = "1"
kind = "ide"
entry-point = "plugin/main.luma"
permissions = ["workspace.read"]
capabilities = ["color-palette"]
requires-luma = ">=1.3.0"
~~~

The proposed metadata fields are: plugin API version, host kind, entry point, supported LUMA versions, declared capabilities, permissions, and plugin dependencies. A registry can index this metadata, but LPM must treat it as descriptive until a plugin host enforces it.

## Security requirements for the dedicated plugin phase

- Deny permissions by default and request only declared capabilities.
- Do not load native code from untrusted publishers in-process.
- Verify signatures and provenance before trusting publisher identity.
- Define a stable, versioned host ABI and explicit memory ownership.
- Support disable, unload, crash isolation and compatibility checks.
- Never interpret a manifest declaration as proof that a plugin obeys its permissions.

The actual plugin lifecycle and marketplace are intentionally deferred to the dedicated plugin phase.
