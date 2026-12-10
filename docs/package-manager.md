# LPM — LUMA Package Manager

LPM ships in the same Python distribution as LUMA. Install the project with `pip install -e .`; this provides both `luma` and `lpm`.

## Commands

| Command | Behavior |
|---|---|
| `lpm init [name]` | Create a non-overwriting `luma.toml` manifest |
| `lpm install [name ...]` | Install named packages, or all manifest dependencies when no names are supplied |
| `lpm uninstall name ...` | Remove direct dependencies and prune packages no longer in the resolved graph |
| `lpm update` | Re-resolve manifest ranges to the newest compatible versions |
| `lpm list` | Display locked packages and their dependency edges |
| `lpm search query` | Search registry metadata |
| `lpm info name` | Display published versions and package metadata |
| `lpm publish` | Validate, archive and explicitly publish the current package |
| `lpm version` | Display LPM version |
| `lpm help` | Show command help |

A package can also be added by editing `[dependencies]` or `[dev-dependencies]` and running `lpm install`. For example, `http = "^1.2.0"`. Installation never executes package code.

## Registry selection

Set `[registry].url` in the project manifest or override it with `LUMA_REGISTRY`. Registries can use HTTPS or a local `file://` directory. Plain HTTP is permitted only for localhost development registries. The default endpoint is `https://registry.luma-lang.org`; a hosted public service is not currently operated by this repository, so commands against it will report connection/registry errors until a compatible service is deployed.

Publishing to an HTTP(S) registry requires `LUMA_REGISTRY_TOKEN` in the environment. Never put tokens in manifests. Local file registries are useful for development and tests and do not require credentials.

## Local registry quick start

Create a registry directory and configure a project:

```toml
[project]
name = "sample-app"
version = "1.0.0"
description = "A LUMA app"
entry-point = "main.luma"
requires-luma = ">=0.4.0"

[registry]
url = "file:///absolute/path/to/registry"

[dependencies]
greeting = "^1.0.0"
```

Publish a package directory containing `luma.toml` and its declared entry point using `LUMA_REGISTRY=file:///absolute/path/to/registry lpm publish`. In another project, run `lpm install`. See `examples/packages/greeting`.

## Storage and offline use

Resolved packages are installed under `.luma/packages/<name>/<version>/`; downloaded archives are cached in `.luma/cache/`. The `luma.lock` file pins exact versions, registry sources, SHA-256 archive hashes, and dependency edges. When a matching cached archive exists, installation can proceed without contacting the registry. Commit `luma.toml` and `luma.lock`; do not commit `.luma/`.
