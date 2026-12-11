# LUMA plugin package manifest (experimental)

LUMA plugin packages are still **not automatically loaded**. LPM validates and preserves plugin declarations. LUMA now exposes a versioned host-side registration API for trusted embedding applications, but it does not import installed plugin entry points, enforce package-declared permissions, or sandbox plugin code.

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

## Host API version 1

A trusted Python embedding application can register host functions before creating an interpreter:

```python
from luma.cli import compile_source
from luma.interpreter import Interpreter
from luma.plugin_api import PluginHost

host = PluginHost(granted_capabilities={"editor.panel"})
host.register_function(
    "editor_tools",
    "open_panel",
    lambda title: print(f"Opening {title}"),
    minimum=1,
    maximum=1,
    capability="editor.panel",
)

source = 'plugins.editor_tools.open_panel("Inspector")'
program = compile_source(source, "app.luma")
interpreter = Interpreter(source=source, filename="app.luma", plugin_host=host)
interpreter.run(program)
```

The LUMA namespace is `plugins.<plugin_id>.<function>`. Plugin and function identifiers are validated, duplicate registrations are rejected, and argument counts are checked by the normal LUMA native-function runtime. Namespaces are read-only from LUMA code. The API version is available as `PLUGIN_API_VERSION` and is currently `"1"`.

Capabilities are explicit host grants. A registration that names a capability is rejected unless the host granted it when constructing `PluginHost`. Functions without a capability are treated as host-provided pure/public functions; the host remains responsible for ensuring that claim is true.

This API is currently available to the Python interpreter only; the compiler-generated native runtime does not yet expose the same host contract. This API is an embedding boundary for trusted Python callbacks, **not** a sandbox for third-party code. It does not read manifests, load plugin packages, or execute a plugin's `.luma` entry point. The embedding application must choose and register trusted callbacks explicitly.

## Security semantics

`permissions` and manifest `capabilities` are declarations only; they are not automatically connected to the host API's explicit capability grants. The host API checks grants when a trusted embedding application registers a callback, but Python callbacks still execute in the host process. An installed package's LUMA source runs with the host process's permissions when imported. Do not install untrusted packages on the assumption that either mechanism is a sandbox.

Executable plugin support requires a stable runtime host contract and checks at every sensitive capability boundary. Untrusted plugins will require an enforced isolation boundary; a manifest or same-process permission prompt is not sufficient. Native extensions remain a separate future ABI and are not loaded by this metadata format.

## Compatibility

The manifest schema is experimental and may change before the first executable plugin host is released. Plugins must not claim compatibility merely because their manifest validates. Registry metadata is not proof of package safety or publisher trust.
