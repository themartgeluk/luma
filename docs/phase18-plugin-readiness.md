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

## Phase 18 implementation completed so far\n\n- LPM now rejects incomplete plugin manifests, unknown fields, invalid kinds/API versions, unsafe entry-point paths, malformed LUMA version constraints, invalid/duplicate permission and capability identifiers, and oversized identifier lists.\n- Publishing checks that the declared plugin entry-point file exists in the package.\n- Installing checks that the plugin entry-point is actually present in the downloaded archive and enforces the declared LUMA version requirement.\n- The Cloudflare Worker independently validates plugin metadata so direct API clients cannot bypass the LPM-side schema checks.\n- Added regression tests for invalid manifests and missing plugin entry points, plus a manifest reference document.\n\nThese checks validate metadata and package structure only. They do not execute plugins or enforce runtime permissions.\n\n## Why implementation is gated

A plugin loader would need to call into stable interpreter/runtime interfaces, but those interfaces are not yet unified across the branch lines. A native plugin ABI built now would either expose unstable internals or invent a second runtime contract. A manifest permission list alone cannot constrain code running in the host process.

Therefore this branch deliberately does not add a pretend `lps` command, plugin syntax, dynamic loading, or a permission prompt that is not backed by runtime enforcement.

## Required gates before executable plugins

### Gate A — Phase 17 CI
- Complete both macOS jobs in run 48756843170.
- Investigate and fix any failures; do not treat queued or cancelled jobs as passing.
- Re-run the complete matrix after subsequent integration changes.

### Gate B — Reconcile the language/runtime branch lines
- Review full diffs and tests for PRs #5 and #6 against PRs #7, #8 and #9.
- Preserve all work; do not merge unrelated draft heads blindly.
- Select and document one canonical interpreter, module resolver, compiler and runtime baseline.
- Integrate the C11 runtime with at least one compiler-generated executable and prove ownership/error behavior at the boundary.
- Run the Phase 14 interpreter/typechecker tests and Phase 15/16 quality/package tests together on the reconciled branch.

### Gate C — Define an enforceable host boundary
- Enumerate every host capability reachable from LUMA code (filesystem, network, environment, process, database, native loading).
- Route sensitive operations through explicit host services/capability handles.
- Make denial the default and test that denied operations cannot be reached through alternate imports or standard-library paths.
- Do not call same-process execution a sandbox. If isolation is required for untrusted plugins, use a separately enforced process/OS boundary with a narrow IPC protocol.

### Gate D — Establish the first supported plugin contract
- Start with ordinary LUMA plugins, not native extensions.
- Define manifest schema, API compatibility, deterministic discovery, namespace collision rules, dependency behavior and lifecycle against the canonical module/runtime design.
- Keep package identity/versioning in LPM; do not introduce a second package manager.
- Treat native extensions as a separate opt-in ABI project after the C runtime contract is stable.
- Publish plugin metadata through the existing registry only after server-side archive validation and registry operational/security gates are complete.

## Proposed architecture direction (not implemented)

Keep three distinct artifact classes:

- **Package:** reusable modules resolved and installed by LPM.
- **LUMA plugin:** a package with a validated plugin manifest and entry point, loaded only through an explicit plugin host contract.
- **Native extension:** a separately built artifact using a versioned C ABI, explicit trust, platform/runtime compatibility checks and documented ownership rules.

Keep the manifest declarative. Permission requests are metadata until the runtime checks them at each capability boundary. Native loading must remain disabled by default.

The initial developer workflow should reuse LPM and add plugin-specific validation/run operations only after the runtime contract exists. Do not duplicate install, update, dependency resolution, credentials or registry code.

## Exit criteria

Phase 18 may move from readiness work into executable implementation only when Gates A–C are satisfied and the canonical baseline is recorded. A public marketplace claim additionally requires Gate D's registry validation/deployment requirements. Keep this PR draft until end-to-end plugin creation, test, install, execution, permission-denial and removal tests pass on the supported platform matrix.
