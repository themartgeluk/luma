# Phase 18 — Plugin System Readiness Gate

**Status:** blocked on Phase 17 integration gates.  
**Branch:** `phase-18-plugin-system`, stacked on `phase-17-integration-audit`.  
**Current scope:** readiness gates plus strict plugin-manifest validation in LPM and the registry Worker. No plugin loader, permission enforcement, native ABI, or marketplace execution is claimed.

## Verified baseline

The current repository is split across two incompatible draft lines:

- Phase 13 -> Phase 14: C11 runtime foundation and advanced interpreter/typechecker work.
- Phase 15 -> Phase 16 -> Phase 17: reliability work, LPM/registry, and integration audit.

Phase 17 is still an open draft. Its latest cross-platform run (Actions run 48756843170) currently reports Ubuntu 3.11/3.12 and Windows 3.11/3.12 as successful; macOS 3.11/3.12 remain queued. This is not a complete matrix pass.

The Phase 17 audit documents these blockers:

1. The C11 runtime is a standalone library and is not linked into compiler-generated executables.
2. The compiler-generated native path supports a limited scalar subset. It does not expose a shared runtime host API for plugin registration.
3. Phase 14's advanced features are not part of the Phase 15/16/17 branch chain. Phase 14 itself documents that its native backend rejects most advanced constructs.
4. Phase 16's LPM plugin metadata is only package metadata validation/indexing. It is not a loader, lifecycle, runtime API, or permission enforcement.
5. The interpreter and imported package source execute with the host process's permissions. There is no enforced sandbox.
6. The Cloudflare registry Worker is not deployed, and its publish route does not inspect every tar member server-side. It is not ready for unrestricted public plugin publishing.

## Phase 18 implementation completed so far

- LPM rejects incomplete plugin manifests, unknown fields, invalid kinds/API versions, unsafe entry-point paths, malformed LUMA version constraints, invalid/duplicate permission and capability identifiers, and oversized identifier lists.
- Publishing checks that the declared plugin entry-point file exists in the package.
- Installing checks that the plugin entry-point is actually present in the downloaded archive and enforces the declared LUMA version requirement.
- The Cloudflare Worker independently validates plugin metadata so direct API clients cannot bypass the LPM-side schema checks.
- `lpm plugins` discovers installed plugin packages in deterministic order, validates their manifests and entry-point files, and reports their declared permissions/capabilities without importing or executing plugin code.
- Added regression tests for invalid manifests, missing plugin entry points, and safe discovery without execution, plus a manifest reference document.

These checks validate metadata and package structure only. They do not execute plugins or enforce runtime permissions.