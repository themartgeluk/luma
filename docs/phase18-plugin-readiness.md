# Phase 18 — Plugin System Readiness Gate

**Status:** blocked on Phase 17 integration gates.  
**Branch:** `phase-18-plugin-system`, stacked on `phase-17-integration-audit`.  
**Current scope:** strict plugin-manifest validation, safe installed-package discovery, a Python host API, and a separate versioned C11 plugin host API. Neither runtime loads installed package entry points; no untrusted plugin sandbox or native marketplace execution is claimed.

## Verified baseline

The current repository is split across two incompatible draft lines:

- Phase 13 -> Phase 14: C11 runtime foundation and advanced interpreter/typechecker work.
- Phase 15 -> Phase 16 -> Phase 17: reliability work, LPM/registry, and integration audit.

Phase 17 is still an open draft. Its latest cross-platform run (Actions run 48756843170) currently reports Ubuntu 3.11/3.12 and Windows 3.11/3.12 as successful; macOS 3.11/3.12 remain queued. This is not a complete matrix pass.

The Phase 17 audit documents these blockers:

1. The native compiler now emits VM bytecode and links the C11 runtime/VM into generated executables.
2. The native language profile remains narrower than the Python interpreter, but generated code can access host-registered plugins through property access and native calls.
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
- Brought the Phase 13 C11 runtime library into this branch under `native/runtime/`, reusing the existing runtime rather than creating a parallel implementation.
- Bumped the C runtime ABI to version 2 and introduced plugin host API version 1 with a size-versioned `LumaPluginAPI` descriptor.
- Added explicit host capability grants/revocation, registration of C callbacks under `plugins.<plugin_id>.<function>`, duplicate/identifier validation, call-time arity checks, and call-time capability revalidation.
- Added plugin namespace sealing and read-only object behavior after initialization; late registration and namespace mutation are rejected.
- Added C tests for plugin initialization, lookup, invocation, arity rejection, missing grants, capability revocation, duplicate registrations, sealing and GC retention.
- Added a C11 stack VM with a bounded value stack, GC-rooted VM state, arithmetic/comparison/logical instructions, control flow, property access and host-native function calls.
- Reworked the C compiler backend to emit VM bytecode, export `luma_program_run(LumaRuntime *)`, and build generated executables with the native runtime and VM instead of embedding scalar logic directly in C.
- Added short-circuit logical semantics, native plugin-call dispatch, and compiler regression tests comparing native output with the interpreter.
- Added an embedding integration test that compiles a LUMA program, registers a C plugin in a host harness, and executes `plugins.math_tools.add(...)` through the VM.
- Included native runtime/VM source files in distribution data files so installed compiler packages can build native executables.
- Added a cross-platform CMake/CTest step to the quality workflow and documented the C ABI/VM in `docs/native-plugin-api.md`.
- Added `tests/test_plugins.py` for registration, invocation, arity, capability denial/grant, invalid identifiers, duplicate registration, read-only namespaces, and snapshot behavior.
- Updated `docs/plugin-manifest.md` with the host API contract and an embedding example.

The host APIs are **not sandboxes**. Python and C callbacks execute with the host process's permissions. C capability checks gate calls through `luma_call`, but native callbacks are trusted in-process code and can call public runtime/OS APIs; these checks are cooperative host policy, not a security boundary. Manifest-declared permissions/capabilities are not automatically wired to either host API. Installed plugin package entry points are still not imported or executed; an embedding application must explicitly register trusted callbacks.

## Remaining integration gates

1. The native VM currently supports the scalar/control-flow subset plus plugin property access and calls. User-defined LUMA functions, collections, imports/modules and the full standard library are not yet native-compatible.
2. The Python `PluginHost` and C `LumaPluginAPI` remain separate implementations, not yet one cross-runtime contract.
3. Dynamic library loading, package-to-native-plugin mapping, signature verification, and lifecycle management remain unimplemented.
4. Phase 13/14 and Phase 15/16/17/18 still need a deliberate branch reconciliation. This work does not merge or discard any existing draft branch.
5. The native API ABI was bumped from 1 to 2; downstream C embedders must rebuild against the new header.

The native API is documented in [Native Plugin Host API](native-plugin-api.md). The C runtime build and tests run in the Phase 18 quality matrix.