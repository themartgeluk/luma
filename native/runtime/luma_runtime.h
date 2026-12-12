#ifndef LUMA_RUNTIME_H
#define LUMA_RUNTIME_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LUMA_RUNTIME_ABI_VERSION 2u
#define LUMA_PLUGIN_API_VERSION 1u
#define LUMA_PLUGIN_ARITY_UNBOUNDED SIZE_MAX
#define LUMA_RUNTIME_VERSION "0.1.0"

typedef struct LumaRuntime LumaRuntime;
typedef struct LumaObject LumaObject;
typedef struct LumaValue LumaValue;
typedef struct LumaPluginFunction LumaPluginFunction;
typedef LumaValue (*LumaNativeFn)(LumaRuntime *, const LumaValue *, size_t);

typedef enum {
    LUMA_NIL, LUMA_BOOL, LUMA_NUMBER, LUMA_STRING,
    LUMA_LIST, LUMA_OBJECT, LUMA_NATIVE, LUMA_PLUGIN_FUNCTION, LUMA_FUNCTION
} LumaType;

struct LumaValue {
    LumaType type;
    union {
        bool boolean;
        double number;
        LumaObject *object;
        LumaNativeFn native;
        LumaPluginFunction *plugin_function;
    } as;
};

typedef struct {
    uint32_t abi_version;
    uint32_t struct_size;
    LumaRuntime *runtime;
    void (*register_module_value)(LumaRuntime *, const char *, const char *, LumaValue);
    void (*set_error)(LumaRuntime *, const char *);
} LumaNativeAPI;

typedef bool (*LumaModuleInit)(const LumaNativeAPI *);

typedef struct {
    uint32_t api_version;
    uint32_t struct_size;
    LumaRuntime *runtime;
    bool (*register_function)(LumaRuntime *, const char *, const char *,
                              LumaNativeFn, size_t, size_t, const char *);
    bool (*has_capability)(const LumaRuntime *, const char *);
    void (*set_error)(LumaRuntime *, const char *);
} LumaPluginAPI;

typedef bool (*LumaPluginInit)(const LumaPluginAPI *);

LumaRuntime *luma_runtime_new(void);
void luma_runtime_free(LumaRuntime *);
void luma_runtime_collect(LumaRuntime *);
size_t luma_runtime_heap_bytes(const LumaRuntime *);
size_t luma_runtime_object_count(const LumaRuntime *);
const char *luma_runtime_error(const LumaRuntime *);
void luma_runtime_clear_error(LumaRuntime *);
void luma_runtime_set_error(LumaRuntime *, const char *);
bool luma_runtime_grant_capability(LumaRuntime *, const char *);
bool luma_runtime_revoke_capability(LumaRuntime *, const char *);
bool luma_runtime_has_capability(const LumaRuntime *, const char *);
LumaPluginAPI luma_plugin_api(LumaRuntime *);
bool luma_plugin_register_function(LumaRuntime *, const char *, const char *, LumaNativeFn, size_t, size_t, const char *);
LumaValue luma_runtime_plugins(LumaRuntime *);
bool luma_runtime_seal_plugins(LumaRuntime *);

LumaValue luma_nil(void);
LumaValue luma_bool(bool);
LumaValue luma_number(double);
LumaValue luma_string(LumaRuntime *, const char *);
LumaValue luma_string_n(LumaRuntime *, const char *, size_t);
const char *luma_string_data(LumaValue);
size_t luma_string_byte_length(LumaValue);
int luma_string_compare(LumaValue, LumaValue);
size_t luma_string_length(LumaValue);
LumaValue luma_string_concat(LumaRuntime *, LumaValue, LumaValue);
bool luma_string_index(LumaRuntime *, LumaValue, double, LumaValue *);
LumaValue luma_list(LumaRuntime *);
LumaValue luma_object(LumaRuntime *);
LumaValue luma_native(LumaNativeFn);
LumaValue luma_function_new(LumaRuntime *, size_t entry, size_t arity, LumaValue closure);
bool luma_function_info(LumaValue, size_t *entry, size_t *arity, LumaValue *closure);

bool luma_list_push(LumaRuntime *, LumaValue, LumaValue);
LumaValue luma_list_concat(LumaRuntime *, LumaValue, LumaValue);
bool luma_list_get(LumaRuntime *, LumaValue, size_t, LumaValue *);
bool luma_list_set(LumaRuntime *, LumaValue, size_t, LumaValue);
size_t luma_list_length(LumaValue);
bool luma_object_set(LumaRuntime *, LumaValue, const char *, LumaValue);
bool luma_object_get(LumaRuntime *, LumaValue, const char *, LumaValue *);
size_t luma_object_length(LumaValue);
bool luma_object_freeze(LumaRuntime *, LumaValue);

bool luma_root_push(LumaRuntime *, LumaValue *);
void luma_root_pop(LumaRuntime *, size_t count);
size_t luma_root_count(const LumaRuntime *);

bool luma_truthy(LumaValue);
bool luma_equal(LumaValue, LumaValue);
const char *luma_type_name(LumaValue);
LumaValue luma_to_string(LumaRuntime *, LumaValue);
bool luma_call(LumaRuntime *, LumaValue, const LumaValue *, size_t, LumaValue *);

#ifdef __cplusplus
}
#endif
#endif
