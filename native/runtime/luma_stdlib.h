#ifndef LUMA_STDLIB_H
#define LUMA_STDLIB_H

#include "luma_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Install the native core builtins into a fresh VM globals object.
 *
 * Builtins use the same LumaNativeFn calling convention as trusted host
 * callbacks. luma_call validates the callable and roots argument copies for
 * the complete callback. Each builtin validates its own arity and value
 * types, reports failure through luma_runtime_set_error(), and returns nil
 * when it fails. The globals object remains owned by the caller/runtime.
 */
bool luma_stdlib_install(LumaRuntime *runtime, LumaValue globals);

#ifdef __cplusplus
}
#endif
#endif
