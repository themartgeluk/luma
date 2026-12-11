#include "luma_stdlib.h"

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define LUMA_RANGE_LIMIT 1000000u
#define LUMA_SAFE_INTEGER 9007199254740991.0

static LumaValue builtin_error(LumaRuntime *runtime, const char *message) {
    luma_runtime_set_error(runtime, message);
    return luma_nil();
}

static bool require_arity(LumaRuntime *runtime, size_t count,
                          size_t minimum, size_t maximum,
                          const char *name) {
    if (count >= minimum && count <= maximum) return true;
    char message[192];
    if (minimum == maximum) {
        snprintf(message, sizeof(message), "%s() expects %zu argument(s), got %zu",
                 name, minimum, count);
    } else {
        snprintf(message, sizeof(message), "%s() expects %zu..%zu argument(s), got %zu",
                 name, minimum, maximum, count);
    }
    luma_runtime_set_error(runtime, message);
    return false;
}

static bool require_number(LumaRuntime *runtime, LumaValue value,
                           double *out, const char *name) {
    if (value.type != LUMA_NUMBER || !isfinite(value.as.number)) {
        char message[160];
        snprintf(message, sizeof(message), "%s() expects finite number arguments", name);
        luma_runtime_set_error(runtime, message);
        return false;
    }
    *out = value.as.number;
    return true;
}

static LumaValue builtin_type(LumaRuntime *runtime,
                              const LumaValue *args, size_t count) {
    if (!require_arity(runtime, count, 1, 1, "type")) return luma_nil();
    return luma_string(runtime, luma_type_name(args[0]));
}

static LumaValue builtin_length(LumaRuntime *runtime,
                                const LumaValue *args, size_t count) {
    if (!require_arity(runtime, count, 1, 1, "length")) return luma_nil();
    size_t length = 0;
    switch (args[0].type) {
        case LUMA_STRING: length = luma_string_length(args[0]); break;
        case LUMA_LIST: length = luma_list_length(args[0]); break;
        case LUMA_OBJECT: length = luma_object_length(args[0]); break;
        default: {
            char message[160];
            snprintf(message, sizeof(message), "length() does not support %s",
                     luma_type_name(args[0]));
            return builtin_error(runtime, message);
        }
    }
    return luma_number((double)length);
}

static bool trailing_space_only(const char *text) {
    while (*text == ' ' || *text == '\t' || *text == '\r' || *text == '\n' ||
           *text == '\f' || *text == '\v') text++;
    return *text == '\0';
}

static LumaValue builtin_number(LumaRuntime *runtime,
                                const LumaValue *args, size_t count) {
    if (!require_arity(runtime, count, 1, 1, "number")) return luma_nil();
    if (args[0].type == LUMA_BOOL)
        return luma_number(args[0].as.boolean ? 1.0 : 0.0);
    if (args[0].type == LUMA_NUMBER) return args[0];
    if (args[0].type != LUMA_STRING)
        return builtin_error(runtime, "Cannot convert this value to a number");

    const char *text = luma_string_data(args[0]);
    size_t byte_length = luma_string_byte_length(args[0]);
    if (!text || memchr(text, '\\0', byte_length) != NULL)
        return builtin_error(runtime, "Cannot convert string to a number");
    char *end = NULL;
    errno = 0;
    double value;
    if (strchr(text, '.') != NULL) {
        value = strtod(text, &end);
    } else {
        long long integer = strtoll(text, &end, 10);
        value = (double)integer;
    }
    if (end == text || errno == ERANGE || !trailing_space_only(end))
        return builtin_error(runtime, "Cannot convert string to a number");
    return luma_number(value);
}

static bool range_integer(LumaRuntime *runtime, LumaValue value,
                         int64_t *out) {
    if (value.type != LUMA_NUMBER || !isfinite(value.as.number) ||
        trunc(value.as.number) != value.as.number ||
        value.as.number < -LUMA_SAFE_INTEGER ||
        value.as.number > LUMA_SAFE_INTEGER) {
        luma_runtime_set_error(runtime, "range() arguments must be safe integers");
        return false;
    }
    *out = (int64_t)value.as.number;
    return true;
}

static LumaValue builtin_range(LumaRuntime *runtime,
                               const LumaValue *args, size_t count) {
    if (!require_arity(runtime, count, 1, 3, "range")) return luma_nil();
    int64_t start = 0, stop = 0, step = 1;
    if (count == 1) {
        if (!range_integer(runtime, args[0], &stop)) return luma_nil();
    } else {
        if (!range_integer(runtime, args[0], &start) ||
            !range_integer(runtime, args[1], &stop)) return luma_nil();
        if (count == 3 && !range_integer(runtime, args[2], &step)) return luma_nil();
    }
    if (step == 0) return builtin_error(runtime, "range() step cannot be zero");

    long double distance = step > 0
        ? (long double)stop - (long double)start
        : (long double)start - (long double)stop;
    long double stride = step > 0 ? (long double)step : -(long double)step;
    long double count_value = distance <= 0 ? 0 : ceill(distance / stride);
    if (count_value > (long double)LUMA_RANGE_LIMIT)
        return builtin_error(runtime, "range() result exceeds the collection limit");

    LumaValue result = luma_list(runtime);
    if (result.type != LUMA_LIST) return luma_nil();
    size_t root_base = luma_root_count(runtime);
    if (!luma_root_push(runtime, &result)) return luma_nil();
    bool ok = true;
    for (size_t i = 0; i < (size_t)count_value; i++) {
        long double current = (long double)start +
                              (long double)i * (long double)step;
        if (!luma_list_push(runtime, result, luma_number((double)current))) {
            ok = false;
            break;
        }
    }
    luma_root_pop(runtime, luma_root_count(runtime) - root_base);
    return ok ? result : luma_nil();
}

static LumaValue builtin_clock(LumaRuntime *runtime,
                               const LumaValue *args, size_t count) {
    (void)args;
    if (!require_arity(runtime, count, 0, 0, "clock")) return luma_nil();
    struct timespec now;
    if (timespec_get(&now, TIME_UTC) != TIME_UTC)
        return builtin_error(runtime, "clock() could not read the system clock");
    return luma_number((double)now.tv_sec + (double)now.tv_nsec / 1000000000.0);
}

static LumaValue builtin_input(LumaRuntime *runtime,
                               const LumaValue *args, size_t count) {
    if (!require_arity(runtime, count, 0, 1, "input")) return luma_nil();
    if (count == 1) {
        LumaValue prompt = args[0].type == LUMA_STRING
            ? args[0] : luma_to_string(runtime, args[0]);
        const char *prompt_text = luma_string_data(prompt);
        if (!prompt_text) return builtin_error(runtime, "input() prompt could not be converted to text");
        fputs(prompt_text, stdout);
        fflush(stdout);
    }

    size_t capacity = 128, length = 0;
    char *buffer = (char *)malloc(capacity);
    if (!buffer) return builtin_error(runtime, "input() could not allocate its input buffer");
    int character;
    while ((character = getchar()) != EOF && character != '\n') {
        if (length + 1 >= capacity) {
            if (capacity > SIZE_MAX / 2) {
                free(buffer);
                return builtin_error(runtime, "input() line is too large");
            }
            size_t next_capacity = capacity * 2;
            char *next = (char *)realloc(buffer, next_capacity);
            if (!next) {
                free(buffer);
                return builtin_error(runtime, "input() could not grow its input buffer");
            }
            buffer = next;
            capacity = next_capacity;
        }
        buffer[length++] = (char)character;
    }
    if (character == EOF && length == 0) {
        free(buffer);
        return builtin_error(runtime, "input() reached end of file");
    }
    if (length && buffer[length - 1] == '\r') length--;
    LumaValue result = luma_string_n(runtime, buffer, length);
    free(buffer);
    return result;
}

bool luma_stdlib_install(LumaRuntime *runtime, LumaValue globals) {
    if (!runtime || globals.type != LUMA_OBJECT) {
        luma_runtime_set_error(runtime, "native standard library requires a runtime and globals object");
        return false;
    }
    struct Builtin {
        const char *name;
        LumaNativeFn callback;
    };
    static const struct Builtin builtins[] = {
        {"input", builtin_input},
        {"length", builtin_length},
        {"type", builtin_type},
        {"number", builtin_number},
        {"range", builtin_range},
        {"clock", builtin_clock}
    };
    for (size_t i = 0; i < sizeof(builtins) / sizeof(builtins[0]); i++) {
        if (!luma_object_set(runtime, globals, builtins[i].name,
                             luma_native(builtins[i].callback))) return false;
    }
    return true;
}
