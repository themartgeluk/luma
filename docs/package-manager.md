# LPM — LUMA Package Manager

LPM ships with LUMA and provides package creation, dependency resolution, installation, discovery and publishing. Run lpm help for the installed command list.

## Commands

| Command | Behavior |
|---|---|
| lpm init [name] | Create a manifest and non-overwriting package scaffold |
| lpm install [name ...] | Install named packages or all manifest dependencies |
| lpm uninstall name ... | Remove direct dependencies and prune unused packages |
| lpm update | Re-resolve manifest ranges and update lock pins |
| lpm list | Show locked packages and dependency edges |
| lpm search query | Search names, descriptions, categories and keywords |
| lpm info name | Show package versions and integrity hashes |
| lpm publish | Validate, archive and publish the current package |
| lpm login / logout | Verify and store/remove registry credentials |
| lpm whoami | Show the authenticated publisher |
| lpm owner [package] | Show your publisher identity or package owners |
| lpm version / help | Show version or help |

## Package scaffold and manifest

lpm init creates luma.toml, src/main.luma, README.md, LICENSE, and starter examples/, tests/ and docs/ directories. Existing files are never overwritten.

~~~toml
[project]
name = "image-tools"
version = "1.0.0"
description = "Image utilities for LUMA"
entry-point = "src/main.luma"
requires-luma = ">=1.2.0"
authors = ["Developer"]
license = "MIT"
category = "graphics"
keywords = ["images", "pixels", "graphics"]

[dependencies]
~~~

Supported categories: web-development, databases, networking, graphics, game-development, desktop-applications, ai-machine-learning, automation, developer-tools, file-processing, and utilities.

## Registry and credentials

Set [registry].url in the manifest or override it with LUMA_REGISTRY. HTTPS and local file:// registries are supported; plain HTTP is allowed only on localhost. The default URL is https://registry.luma-lang.org, but no production registry is currently deployed by this repository.

For a hosted registry, run lpm login and paste a publisher token at the hidden prompt. LPM verifies it against /api/v1/whoami before storing it in the user config directory (XDG config on Unix-like systems, APPDATA on Windows). The credential file is written with owner-only permissions where supported. Prefer LUMA_REGISTRY_TOKEN from a secret manager in CI; environment variables take precedence. Never put tokens in a manifest, lockfile, repository or command-line argument.

lpm logout removes the credential for the selected registry. Revoking a token at the registry remains an operator action.

## Local registry quick start

Set a project registry:

~~~toml
[registry]
url = "file:///absolute/path/to/registry"
~~~

Publish with lpm publish; another project can then run lpm install greeting. Local registry publishing is intended for development and tests. The automated test suite uses isolated temporary directories, never a production registry.

## Resolution, integrity and offline use

Requirements support exact versions, *, caret, tilde and comma-separated comparison terms. The resolver selects compatible versions, detects cycles and reports incompatible shared dependencies rather than silently accepting them. It is not yet a full SAT solver with side-by-side versions of one package.

luma.lock pins exact versions, registry source, SHA-256 archive hashes and dependency edges. Normal installs honor pins; lpm update deliberately re-resolves. Cached archives under .luma/cache/ permit offline installation when the exact locked archive is already present. Commit luma.toml and luma.lock; do not commit .luma/.

Package installation never runs arbitrary setup scripts. Imported package modules are still executable LUMA code and must be treated as untrusted until reviewed.
