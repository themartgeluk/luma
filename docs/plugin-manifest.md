# LUMA plugin package manifest (experimental)

LUMA plugins are currently **metadata-only**. LPM can validate and preserve a plugin declaration, but the runtime does not load plugin entry points, expose a plugin host API, enforce requested permissions, or sandbox plugin code.

A plugin is still an ordinary LPM package. It uses the same package identity, version, dependency graph, lockfile, cache, registry and installation workflow. Do not create a second plugin package manager.

## Manifest

A plugin package adds a `[plugin]` table to its normal `luma.toml`:

```toml
[project]
name = "editor_tools"
version = "1.0.0"
description = "Editor integration helpers"
entry-point = "src/main.luma"

[plugin]
api-version = "1"
kind = "ide"
entry-point = "plugin/main.luma"
requires-luma = ">=1.2.0"
permissions = ["workspace.read"]
capabilities = ["editor.panel", "commands.register"]
```

Required fields:

- `api-version`: currently the string `"1"`.
- `kind`: one of `runtime`, `compiler`, `ide`, `tooling`, or `native`.
- `entry-point`: a package-relative path to the plugin's future host entry point.

Optional fields:

- `requires-luma`: a LUMA semantic-version constraint.
- `permissions`: up to 32 unique lowercase permission identifiers.
- `capabilities`: up to 32 unique lowercase capability identifiers.

Identifiers use lowercase segments separated by dots, underscores or hyphens. Unknown fields, duplicate identifiers, empty identifiers and unsafe relative paths are rejected. LPM also verifies that both the regular package entry point and declared plugin entry point exist when publishing or installing the package.

## Current discovery workflow

After installing a package that contains a valid `[plugin]` table, run:

```sh
lpm plugins
```

This scans installed package manifests in deterministic order, verifies package identity and entry-point files remain inside the installed package, and prints the plugin kind plus declared permissions/capabilities. It does not import, execute, enable, disable or remove plugin code. A listed plugin is only structurally valid metadata, not an active plugin.

## Security semantics

`permissions` and `capabilities` are declarations only. They do **not** grant, restrict or prompt for access today. An installed package's LUMA source runs with the host process's permissions when imported. Do not install untrusted packages on the assumption that this metadata is a sandbox.

Executable plugin support requires a stable runtime host contract and checks at every sensitive capability boundary. Untrusted plugins will require an enforced isolation boundary; a manifest or same-process permission prompt is not sufficient. Native extensions remain a separate future ABI and are not loaded by this metadata format.

## Compatibility

The manifest schema is experimental and may change before the first executable plugin host is released. Plugins must not claim compatibility merely because their manifest validates. Registry metadata is not proof of package safety or publisher trust.
