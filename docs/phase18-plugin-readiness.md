# Phase 18 — Plugin System Readiness Gate

**Status:** blocked on Phase 17 integration gates.  
**Branch:** `phase-18-plugin-system`, stacked on `phase-17-integration-audit`.  
**Current scope:** strict plugin-manifest validation, safe installed-package discovery, and the version 1 host-side registration API for trusted embedding applications. No installed-package loader, untrusted plugin sandbox, native ABI, or marketplace execution is claimed.

## Verified baseline

The current repository is split across two incompatible draft lines:

- Phase 13 -> Phase 14: C11 runtime foundation and advanced interpreter/typechecker work.
- Phase 15 -> Phase 16 -> Phase 17: reliability work, LPM/registry, and integration audit.

Phase 17 is still an open draft. Its latest cross-platform run (Actions run 48756843170) currently reports Ubuntu 3.11/3.12 and Windows 3.11/3.12 as successful; macOS 3.11/3.12 remain queued. This is not a complete matrix pass.

The Phase 17 audit documents these blockers:

1. The C11 runtime is a standalone library and is not linked into compiler-generated executables.
2. The compiler-generated native path supports a limited scalar subset. It does not expose a shared runtime host API for plugin registration.
3. Phase 14's advanced features are not part of the Phase 15/16/17 branch chain. Phase 14 itself documents that its native backend rejects most advanced constructs.
4. Phase 16's LPM plugin metadata is package validation/indexing. Phase 18 now adds a host-side API for explicitly registered trusted callbacks, but not a loader for installed plugin packages.
5. The interpreter and imported package source execute with the host process's permissions. There is no enforced sandbox.
6. The Cloudflare registry Worker is not deployed, and its publish route does not inspect every tar member server-side. It is not ready for unrestricted public plugin publishing.

## Phase 18 implementation completed so far

- LPM rejects incomplete plugin manifests, unknown fields, invalid kinds/API versions, unsafe entry-point paths, malformed LUMA version constraints, invalid/duplicate permission and capability identifiers, and oversized identifier lists.
- Publishing checks that the declared plugin entry-point file exists in the package.
- Installing checks that the plugin entry-point is actually present in the downloaded archive and enforces the declared LUMA version requirement.
- The Cloudflare Worker independently validates plugin metadata so direct API clients cannot bypass the LPM-side schema checks.
- `lpm plugins` discovers installed plugin packages in deterministic order, validates their manifests and entry-point files, and reports their declared permissions/capabilities without importing or executing plugin code.
- Added `luma.plugin_api.PluginHost`, API version `"1"`, for trusted Python embedding applications to register namespaced native functions.
- LUMA code can call registered functions as `plugins.<plugin_id>.<function>(...)`; argument counts use the existing native-function runtime checks.
- Plugin/function/capability identifiers are validated, duplicate functions are rejected, and capability-bearing registrations require an explicit host grant.
- Plugin namespaces are read-only from LUMA code. Each Interpreter receives a detached snapshot, so later host registrations do not silently change an already-created interpreter.
- The Interpreter accepts an explicit `plugin_host=` argument. Without one, no `plugins` namespace is installed.
- Added `tests/test_plugins.py` for registration, invocation, arity, capability denial/grant, invalid identifiers, duplicate registration, read-only namespaces, and snapshot behavior.
- Updated `docs/plugin-manifest.md` with the host API contract and an embedding example.

The host API is **not a sandbox**. Registered Python callbacks execute with the host process's permissions. Manifest-declared permissions/capabilities are not automatically wired to host grants. Installed plugin package entry points are still not imported or executed; an embedding application must explicitly register trusted callbacks.