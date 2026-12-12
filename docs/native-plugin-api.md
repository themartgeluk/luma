# Native Plugin Host API v1

The C11 runtime exposes a versioned host registration API and a stack-based bytecode VM. The native compiler emits bytecode that this VM executes. The generated C translation unit exports `luma_program_run(LumaRuntime *)`, allowing an embedding host to register trusted callbacks before execution. This is not a dynamic-library loader.

## Versioning

- Runtime ABI: `LUMA_RUNTIME_ABI_VERSION == 2`.
- Plugin host API: `LUMA_PLUGIN_API_VERSION == 1`.
- A host must compile against the same runtime ABI. ABI 1 and ABI 2 are not declared binary-compatible because `LumaValue` gained a plugin-function value kind.
- `LumaPluginAPI.struct_size` lets a plugin reject a host API descriptor that is too small for the API version it expects.

## Host initialization

The embedding host creates a runtime, grants capabilities, obtains the API descriptor, and explicitly calls trusted plugin initialization functions:

```c
#include "luma_runtime.h"

static LumaValue add_numbers(LumaRuntime *rt, const LumaValue *args, size_t count) {
    (void)rt;
    if (count != 2 || args[0].type != LUMA_NUMBER || args[1].type != LUMA_NUMBER)
        return luma_nil();
    return luma_number(args[0].as.number + args[1].as.number);
}

static bool math_plugin_init(const LumaPluginAPI *api) {
    if (!api || api->api_version != LUMA_PLUGIN_API_VERSION ||
        api->struct_size < sizeof(LumaPluginAPI)) return false;
    return api->register_function(api->runtime, "math_tools", "add",
                                  add_numbers, 2, 2, "math.add");
}

int main(void) {
    LumaRuntime *runtime = luma_runtime_new();
    if (!runtime) return 1;
    if (!luma_runtime_grant_capability(runtime, "math.add")) return 1;

    LumaPluginAPI api = luma_plugin_api(runtime);
    if (!math_plugin_init(&api)) return 1;
    if (!luma_runtime_seal_plugins(runtime)) return 1;

    /* A generated program's luma_program_run(runtime) can now call the plugin. */
    luma_runtime_free(runtime);
    return 0;
}
```

The host is responsible for deciding which plugin initialization functions it trusts. The runtime does not search for, open, download, or load plugin binaries.

## Function registration and calls

A registered function appears in the runtime's plugin namespace as:

`plugins.<plugin_id>.<function_name>`

Identifiers are validated. Duplicate registrations are rejected. The runtime checks the declared minimum/maximum argument count at every call. Use `LUMA_PLUGIN_ARITY_UNBOUNDED` for a variadic upper bound.

The callback receives the runtime, a rooted argument array, and the argument count. Any managed values retained beyond the callback must be rooted by the host using the runtime root API. Returned managed values must be rooted before a later allocation can trigger collection.

## Capabilities

The host grants capabilities before plugin initialization. A registration that names a capability is rejected unless it has been granted. The runtime checks the grant again on every call, so revoking a capability prevents subsequent calls to functions registered against it.

Capability names follow the lowercase dotted/hyphenated identifier format. The `LumaPluginAPI` descriptor does not include a capability-grant operation. However, native callbacks are trusted in-process C code: they receive the runtime pointer and can call other public runtime or operating-system APIs. Capability checks gate calls made through `luma_call`; they are cooperative host policy, not a security boundary against malicious native code or an OS sandbox. Only register C callbacks supplied by a trusted embedding host.

## Sealing

After all trusted plugins initialize, the host calls `luma_runtime_seal_plugins`. This freezes the root plugin namespace and every plugin namespace, preventing later mutation through `luma_object_set`. Registration after sealing is rejected. Sealing is idempotent.

## Current limits

- No dynamic library loading, package-to-native-binary mapping, signature verification, or plugin discovery is implemented.
- This API is not yet connected to the Python `PluginHost` implementation through a cross-language bridge.
- Generated executables statically include the C11 runtime and VM sources. They do not require Python or the LUMA package at runtime.
- The C11 stack VM implements bytecode property access and native calls, including `plugins.<plugin_id>.<function>(...)`. The generated compiler output exports `luma_program_run(LumaRuntime *)` so an embedding host can register plugins before executing compiled code.
- This does not sandbox untrusted code. Only register callbacks supplied by a trusted embedding host.

The CMake test target verifies registration, namespace lookup, calls, arity rejection, capability denial/revocation, duplicate rejection, sealing, GC retention and VM dispatch. Python compiler tests verify standalone builds, interpreter parity for the supported subset, short-circuit semantics and an embedded compiled program invoking a host plugin.
