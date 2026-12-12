#include "luma_vm.h"
#include "luma_stdlib.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

typedef struct {
    size_t return_ip;
    size_t args_base;
    size_t argc;
    LumaValue locals;
    unsigned long long loop_counts[LUMA_VM_MAX_LOOP_SLOTS];
} LumaVMFrame;

typedef struct {
    LumaRuntime *runtime;
    LumaValue globals;
    LumaValue *stack;
    size_t stack_capacity;
    size_t stack_size;
    size_t root_base;
    size_t frame_count;
    LumaVMFrame frames[LUMA_VM_MAX_FRAMES];
    unsigned long long loop_counts[LUMA_VM_MAX_LOOP_SLOTS];
} LumaVM;

static LumaValue *active_locals(LumaVM *vm) {
    return vm->frame_count ? &vm->frames[vm->frame_count - 1].locals : &vm->globals;
}

#define LUMA_ENV_PARENT_KEY "\x01luma_parent"

static bool environment_get(LumaVM *vm, LumaValue environment,
                            const char *name, LumaValue *out) {
    LumaValue current = environment;
    for (size_t depth = 0; depth < LUMA_VM_MAX_FRAMES + 1; depth++) {
        if (current.type != LUMA_OBJECT) break;
        if (luma_object_get(vm->runtime, current, name, out)) return true;
        luma_runtime_clear_error(vm->runtime);
        LumaValue parent;
        if (!luma_object_get(vm->runtime, current, LUMA_ENV_PARENT_KEY, &parent)) {
            luma_runtime_clear_error(vm->runtime);
            break;
        }
        current = parent;
    }
    luma_runtime_set_error(vm->runtime, "undefined variable in lexical environment");
    return false;
}

static bool environment_assign(LumaVM *vm, LumaValue environment,
                               const char *name, LumaValue value) {
    LumaValue current = environment;
    for (size_t depth = 0; depth < LUMA_VM_MAX_FRAMES + 1; depth++) {
        if (current.type != LUMA_OBJECT) break;
        LumaValue ignored;
        if (luma_object_get(vm->runtime, current, name, &ignored)) {
            return luma_object_set(vm->runtime, current, name, value);
        }
        luma_runtime_clear_error(vm->runtime);
        LumaValue parent;
        if (!luma_object_get(vm->runtime, current, LUMA_ENV_PARENT_KEY, &parent)) {
            luma_runtime_clear_error(vm->runtime);
            break;
        }
        current = parent;
    }
    luma_runtime_set_error(vm->runtime, "assignment target is not defined in lexical environment");
    return false;
}

static unsigned long long *active_loop_counts(LumaVM *vm) {
    return vm->frame_count ? vm->frames[vm->frame_count - 1].loop_counts : vm->loop_counts;
}

static int vm_error(LumaVM *vm, int line, const char *message) {
    char buffer[512];
    snprintf(buffer, sizeof(buffer), "LUMA runtime error at line %d: %s", line, message);
    luma_runtime_set_error(vm->runtime, buffer);
    return 70;
}

static bool push(LumaVM *vm, LumaValue value, int line) {
    if (vm->stack_size >= vm->stack_capacity)
        return vm_error(vm, line, "native VM stack overflow") == 0;
    vm->stack[vm->stack_size++] = value;
    return true;
}

static bool pop(LumaVM *vm, LumaValue *value, int line) {
    if (!vm->stack_size) {
        vm_error(vm, line, "native VM stack underflow");
        return false;
    }
    *value = vm->stack[--vm->stack_size];
    vm->stack[vm->stack_size] = luma_nil();
    return true;
}

static bool peek(LumaVM *vm, size_t depth, LumaValue *value, int line) {
    if (depth >= vm->stack_size) {
        vm_error(vm, line, "native VM stack underflow");
        return false;
    }
    *value = vm->stack[vm->stack_size - depth - 1];
    return true;
}

static bool number_value(LumaVM *vm, LumaValue value, double *number, int line) {
    if (value.type != LUMA_NUMBER)
        return vm_error(vm, line, "numeric operation requires number operands") == 0;
    *number = value.as.number;
    return true;
}

static bool list_index(LumaVM *vm, LumaValue index_value, LumaValue list,
                         size_t *index, int line) {
    if (index_value.type != LUMA_NUMBER || !isfinite(index_value.as.number) ||
        floor(index_value.as.number) != index_value.as.number)
        return vm_error(vm, line, "list indexes must be integers") == 0;
    size_t length = luma_list_length(list);
    double raw = index_value.as.number;
    if (raw < 0) raw += (double)length;
    if (raw < 0 || raw >= (double)length)
        return vm_error(vm, line, "list index out of bounds") == 0;
    *index = (size_t)raw;
    return true;
}

static bool compare_values(LumaVM *vm, LumaValue left, LumaValue right,
                           LumaOpcode opcode, bool *result, int line) {
    int comparison = 0;
    if (left.type == LUMA_NUMBER && right.type == LUMA_NUMBER) {
        comparison = left.as.number < right.as.number ? -1 :
                     left.as.number > right.as.number ? 1 : 0;
    } else if (left.type == LUMA_STRING && right.type == LUMA_STRING) {
        comparison = luma_string_compare(left, right);
    } else {
        return vm_error(vm, line, "ordered comparison requires two numbers or two strings") == 0;
    }
    switch (opcode) {
        case LUMA_OP_LESS: *result = comparison < 0; break;
        case LUMA_OP_LESS_EQUAL: *result = comparison <= 0; break;
        case LUMA_OP_GREATER: *result = comparison > 0; break;
        case LUMA_OP_GREATER_EQUAL: *result = comparison >= 0; break;
        default: return vm_error(vm, line, "invalid comparison opcode") == 0;
    }
    return true;
}


static bool opcode_requires_text(LumaOpcode opcode) {
    switch (opcode) {
        case LUMA_OP_DEFINE: case LUMA_OP_LOAD: case LUMA_OP_STORE:
        case LUMA_OP_DEFINE_LOCAL: case LUMA_OP_LOAD_LOCAL: case LUMA_OP_STORE_LOCAL:
        case LUMA_OP_BIND_ARG: case LUMA_OP_GET_PROPERTY: case LUMA_OP_SET_PROPERTY:
        case LUMA_OP_REPEAT_INIT: case LUMA_OP_REPEAT_TEST:
        case LUMA_OP_REPEAT_DECREMENT:
            return true;
        default:
            return false;
    }
}

static bool opcode_is_valid(LumaOpcode opcode) {
    return opcode >= LUMA_OP_HALT && opcode <= LUMA_OP_MAKE_FUNCTION;
}

static int verify_error(char *buffer, size_t size, size_t index, const char *reason) {
    if (buffer && size) snprintf(buffer, size, "bytecode instruction %zu: %s", index, reason);
    return 70;
}

static bool verify_function_entry(const LumaInstruction *instructions,
                                  size_t instruction_count, size_t entry_index,
                                  size_t expected_arity) {
    if (entry_index >= instruction_count) return false;
    const LumaInstruction *entry = &instructions[entry_index];
    if (entry->opcode != LUMA_OP_CHECK_ARITY ||
        entry->operand < 0 || (size_t)entry->operand != expected_arity)
        return false;
    size_t cursor = entry_index + 1;
    for (size_t argument = 0; argument < expected_arity; argument++, cursor++) {
        if (cursor >= instruction_count ||
            instructions[cursor].opcode != LUMA_OP_BIND_ARG ||
            instructions[cursor].operand != (int)argument)
            return false;
    }
    return cursor < instruction_count &&
           instructions[cursor].opcode == LUMA_OP_ENTER_FUNCTION;
}

static bool verifier_stack_effect(const LumaInstruction *in,
                                  size_t *required, int *delta) {
    *required = 0;
    *delta = 0;
    switch (in->opcode) {
        case LUMA_OP_PUSH_NIL: case LUMA_OP_PUSH_BOOL: case LUMA_OP_PUSH_NUMBER:
        case LUMA_OP_PUSH_STRING: case LUMA_OP_LOAD: case LUMA_OP_LOAD_LOCAL:
        case LUMA_OP_NEW_LIST: case LUMA_OP_NEW_OBJECT: case LUMA_OP_MAKE_FUNCTION:
        case LUMA_OP_REPEAT_TEST:
            *delta = 1; return true;
        case LUMA_OP_DEFINE: case LUMA_OP_STORE: case LUMA_OP_POP:
        case LUMA_OP_PRINT: case LUMA_OP_DEFINE_LOCAL: case LUMA_OP_STORE_LOCAL:
        case LUMA_OP_REPEAT_INIT:
            *required = 1; *delta = -1; return true;
        case LUMA_OP_NEGATE: case LUMA_OP_NOT: case LUMA_OP_TO_BOOL:
            *required = 1; return true;
        case LUMA_OP_ADD: case LUMA_OP_SUBTRACT: case LUMA_OP_MULTIPLY:
        case LUMA_OP_DIVIDE: case LUMA_OP_REMAINDER: case LUMA_OP_POWER:
        case LUMA_OP_EQUAL: case LUMA_OP_NOT_EQUAL: case LUMA_OP_LESS:
        case LUMA_OP_LESS_EQUAL: case LUMA_OP_GREATER: case LUMA_OP_GREATER_EQUAL:
        case LUMA_OP_AND: case LUMA_OP_OR: case LUMA_OP_GET_INDEX:
            *required = 2; *delta = -1; return true;
        case LUMA_OP_GET_PROPERTY:
            *required = 1; return true;
        case LUMA_OP_LIST_APPEND: case LUMA_OP_SET_PROPERTY:
            *required = 2; *delta = -1; return true;
        case LUMA_OP_SET_INDEX:
            *required = 3; *delta = -3; return true;
        case LUMA_OP_CALL:
            *required = (size_t)in->operand + 1;
            *delta = -in->operand; return true;
        case LUMA_OP_CALL_USER: {
            size_t argc = (size_t)in->number;
            *required = argc;
            *delta = 1 - (int)argc;
            return true;
        }
        case LUMA_OP_JUMP_IF_FALSE:
            *required = 1; *delta = -1; return true;
        case LUMA_OP_RETURN:
            if (in->operand) { *required = 1; *delta = -1; }
            return true;
        case LUMA_OP_HALT: case LUMA_OP_JUMP: case LUMA_OP_CHECK_ARITY:
        case LUMA_OP_BIND_ARG: case LUMA_OP_ENTER_FUNCTION:
        case LUMA_OP_LOOP_RESET: case LUMA_OP_LOOP_GUARD:
        case LUMA_OP_REPEAT_DECREMENT:
            return true;
        default:
            return false;
    }
}

static bool verifier_enqueue(size_t target, size_t depth, size_t count,
                             int *depths, size_t *queue, size_t *tail,
                             char *error_buffer, size_t error_buffer_size) {
    if (target >= count) {
        verify_error(error_buffer, error_buffer_size, target,
                     "reachable control flow falls outside bytecode");
        return false;
    }
    if (depths[target] >= 0) {
        if ((size_t)depths[target] != depth) {
            verify_error(error_buffer, error_buffer_size, target,
                         "inconsistent operand stack depth at control-flow merge");
            return false;
        }
        return true;
    }
    if (depth > LUMA_VM_MAX_STACK) {
        verify_error(error_buffer, error_buffer_size, target,
                     "verified operand stack exceeds VM limit");
        return false;
    }
    depths[target] = (int)depth;
    queue[(*tail)++] = target;
    return true;
}

/* Analyze the main body and every declared function body independently.
 * Calls are modeled as consuming callee+arguments and producing one result.
 * This proves stack safety for reachable control-flow paths, not value types. */
static int verify_stack_flow(const LumaInstruction *instructions, size_t count,
                             char *error_buffer, size_t error_buffer_size) {
    if (count > SIZE_MAX / sizeof(int) || count > SIZE_MAX / sizeof(size_t))
        return verify_error(error_buffer, error_buffer_size, 0,
                            "verifier workspace size overflows");
    int *depths = (int *)malloc(count * sizeof(int));
    size_t *queue = (size_t *)malloc(count * sizeof(size_t));
    if (!depths || !queue) {
        free(depths); free(queue);
        return verify_error(error_buffer, error_buffer_size, 0,
                            "unable to allocate verifier workspace");
    }
    for (size_t i = 0; i < count; i++) depths[i] = -1;
    size_t head = 0, tail = 0;
    if (!verifier_enqueue(0, 0, count, depths, queue, &tail,
                          error_buffer, error_buffer_size)) {
        free(depths); free(queue); return 70;
    }
    /* Function prologues are entered by CALL, then ENTER_FUNCTION clears args. */
    for (size_t i = 0; i < count; i++) {
        if (instructions[i].opcode != LUMA_OP_MAKE_FUNCTION &&
            instructions[i].opcode != LUMA_OP_CALL_USER) continue;
        size_t entry = (size_t)instructions[i].operand;
        size_t arity = instructions[i].opcode == LUMA_OP_MAKE_FUNCTION
            ? (size_t)instructions[i].number : (size_t)instructions[i].number;
        size_t body = entry + 1 + arity + 1;
        if (body < count &&
            !verifier_enqueue(body, 0, count, depths, queue, &tail,
                              error_buffer, error_buffer_size)) {
            free(depths); free(queue); return 70;
        }
    }

    while (head < tail) {
        size_t ip = queue[head++];
        const LumaInstruction *in = &instructions[ip];
        size_t required = 0;
        int delta = 0;
        if (!verifier_stack_effect(in, &required, &delta)) {
            verify_error(error_buffer, error_buffer_size, ip,
                         "opcode has no verifier stack contract");
            free(depths); free(queue); return 70;
        }
        size_t before = (size_t)depths[ip];
        if (before < required) {
            verify_error(error_buffer, error_buffer_size, ip,
                         "operand stack underflow on reachable path");
            free(depths); free(queue); return 70;
        }
        size_t after = delta < 0 ? before - (size_t)(-delta)
                                : before + (size_t)delta;
        if (after > LUMA_VM_MAX_STACK) {
            verify_error(error_buffer, error_buffer_size, ip,
                         "verified operand stack exceeds VM limit");
            free(depths); free(queue); return 70;
        }
        if (in->opcode == LUMA_OP_HALT || in->opcode == LUMA_OP_RETURN) continue;
        if (in->opcode == LUMA_OP_JUMP) {
            if (!verifier_enqueue((size_t)in->operand, after, count, depths,
                                  queue, &tail, error_buffer, error_buffer_size)) {
                free(depths); free(queue); return 70;
            }
            continue;
        }
        if (in->opcode == LUMA_OP_JUMP_IF_FALSE &&
            !verifier_enqueue((size_t)in->operand, after, count, depths,
                              queue, &tail, error_buffer, error_buffer_size)) {
            free(depths); free(queue); return 70;
        }
        if (!verifier_enqueue(ip + 1, after, count, depths, queue, &tail,
                              error_buffer, error_buffer_size)) {
            free(depths); free(queue); return 70;
        }
    }
    free(depths); free(queue);
    return 0;
}

int luma_vm_verify(const LumaInstruction *instructions, size_t instruction_count,
                   char *error_buffer, size_t error_buffer_size) {
    if (error_buffer && error_buffer_size) error_buffer[0] = '\0';
    if (!instructions || instruction_count == 0)
        return verify_error(error_buffer, error_buffer_size, 0, "empty or missing instruction stream");
    if (instruction_count > (size_t)INT_MAX)
        return verify_error(error_buffer, error_buffer_size, 0, "instruction stream is too large");

    bool has_halt = false;
    for (size_t i = 0; i < instruction_count; i++) {
        const LumaInstruction *in = &instructions[i];
        if (in->opcode == LUMA_OP_HALT) has_halt = true;
        if (!opcode_is_valid(in->opcode))
            return verify_error(error_buffer, error_buffer_size, i, "unknown opcode");
        if (in->line < 0)
            return verify_error(error_buffer, error_buffer_size, i, "negative source line");
        if (opcode_requires_text(in->opcode) && (!in->text || !in->text[0]))
            return verify_error(error_buffer, error_buffer_size, i, "required text operand is missing");
        if (in->opcode == LUMA_OP_PUSH_STRING && !in->text && in->text_length)
            return verify_error(error_buffer, error_buffer_size, i, "string data is missing");
        if ((in->opcode == LUMA_OP_JUMP || in->opcode == LUMA_OP_JUMP_IF_FALSE ||
             in->opcode == LUMA_OP_MAKE_FUNCTION || in->opcode == LUMA_OP_CALL_USER) &&
            (in->operand < 0 || (size_t)in->operand >= instruction_count))
            return verify_error(error_buffer, error_buffer_size, i, "control-flow or function target is outside bytecode");
        if ((in->opcode == LUMA_OP_CALL || in->opcode == LUMA_OP_CALL_USER) &&
            (in->opcode == LUMA_OP_CALL ? in->operand < 0 || (unsigned)in->operand > LUMA_VM_MAX_STACK :
             !isfinite(in->number) || in->number < 0 || in->number > (double)LUMA_VM_MAX_STACK ||
             floor(in->number) != in->number))
            return verify_error(error_buffer, error_buffer_size, i, "invalid call argument count");
        if (in->opcode == LUMA_OP_MAKE_FUNCTION) {
            if (!isfinite(in->number) || in->number < 0 ||
                in->number > (double)LUMA_VM_MAX_STACK || floor(in->number) != in->number)
                return verify_error(error_buffer, error_buffer_size, i, "invalid function arity");
            if (!verify_function_entry(instructions, instruction_count,
                                        (size_t)in->operand, (size_t)in->number))
                return verify_error(error_buffer, error_buffer_size, i, "function target has an invalid arity or entry prologue");
        }
        if (in->opcode == LUMA_OP_CALL_USER) {
            if (!verify_function_entry(instructions, instruction_count,
                                        (size_t)in->operand, (size_t)in->number))
                return verify_error(error_buffer, error_buffer_size, i, "legacy function target has an invalid entry prologue");
        }
        if (in->opcode == LUMA_OP_CHECK_ARITY &&
            (in->operand < 0 || (unsigned)in->operand > LUMA_VM_MAX_STACK))
            return verify_error(error_buffer, error_buffer_size, i, "function arity check is out of range");
        if (in->opcode == LUMA_OP_PUSH_NUMBER && !isfinite(in->number))
            return verify_error(error_buffer, error_buffer_size, i, "numeric literal is not finite");
        if (in->opcode == LUMA_OP_PUSH_BOOL && in->operand != 0 && in->operand != 1)
            return verify_error(error_buffer, error_buffer_size, i, "boolean operand must be zero or one");
        if (in->opcode == LUMA_OP_BIND_ARG && in->operand < 0)
            return verify_error(error_buffer, error_buffer_size, i, "negative argument binding index");
        if ((in->opcode == LUMA_OP_LOOP_RESET || in->opcode == LUMA_OP_LOOP_GUARD) &&
            (in->operand < 0 || (unsigned)in->operand >= LUMA_VM_MAX_LOOP_SLOTS))
            return verify_error(error_buffer, error_buffer_size, i, "loop counter slot is out of range");
        if (in->opcode == LUMA_OP_RETURN && in->operand != 0 && in->operand != 1)
            return verify_error(error_buffer, error_buffer_size, i, "return operand must be zero or one");
    }
    if (!has_halt)
        return verify_error(error_buffer, error_buffer_size, instruction_count - 1,
                            "instruction stream has no halt instruction");
    if (verify_stack_flow(instructions, instruction_count,
                          error_buffer, error_buffer_size) != 0) return 70;
    return 0;
}

static int execute_one(LumaVM *vm, const LumaInstruction *code,
                       size_t count, size_t *ip) {
    const LumaInstruction *in = &code[*ip];
    LumaValue a, b, result;
    double x, y;
    bool boolean;
    switch (in->opcode) {
        case LUMA_OP_HALT:
            return 1;
        case LUMA_OP_PUSH_NIL:
            return push(vm, luma_nil(), in->line) ? 0 : 70;
        case LUMA_OP_PUSH_BOOL:
            return push(vm, luma_bool(in->operand != 0), in->line) ? 0 : 70;
        case LUMA_OP_PUSH_NUMBER:
            return push(vm, luma_number(in->number), in->line) ? 0 : 70;
        case LUMA_OP_PUSH_STRING:
            result = luma_string_n(vm->runtime, in->text ? in->text : "",
                                   in->text ? in->text_length : 0);
            if (luma_runtime_error(vm->runtime)) return 70;
            return push(vm, result, in->line) ? 0 : 70;
        case LUMA_OP_DEFINE:
        case LUMA_OP_STORE:
            if (!pop(vm, &a, in->line)) return 70;
            if (!luma_object_set(vm->runtime, vm->globals, in->text, a))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return 0;
        case LUMA_OP_LOAD:
            if (in->text && strcmp(in->text, "plugins") == 0)
                return push(vm, luma_runtime_plugins(vm->runtime), in->line) ? 0 : 70;
            if (!luma_object_get(vm->runtime, vm->globals, in->text, &a))
                return vm_error(vm, in->line, "undefined variable in native VM");
            return push(vm, a, in->line) ? 0 : 70;
        case LUMA_OP_DEFINE_LOCAL:
        case LUMA_OP_STORE_LOCAL:
            if (!vm->frame_count) return vm_error(vm, in->line, "local operation outside a function");
            if (!pop(vm, &a, in->line)) return 70;
            if (in->opcode == LUMA_OP_DEFINE_LOCAL) {
                if (!luma_object_set(vm->runtime, *active_locals(vm), in->text, a))
                    return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            } else if (!environment_assign(vm, *active_locals(vm), in->text, a)) {
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            }
            return 0;
        case LUMA_OP_LOAD_LOCAL:
            if (!vm->frame_count) return vm_error(vm, in->line, "local load outside a function");
            if (!environment_get(vm, *active_locals(vm), in->text, &a))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return push(vm, a, in->line) ? 0 : 70;
        case LUMA_OP_POP:
            return pop(vm, &a, in->line) ? 0 : 70;
        case LUMA_OP_NEGATE:
        case LUMA_OP_NOT:
            if (!pop(vm, &a, in->line)) return 70;
            if (in->opcode == LUMA_OP_NOT)
                result = luma_bool(!luma_truthy(a));
            else {
                if (!number_value(vm, a, &x, in->line)) return 70;
                result = luma_number(-x);
            }
            return push(vm, result, in->line) ? 0 : 70;
        case LUMA_OP_TO_BOOL:
            if (!pop(vm, &a, in->line)) return 70;
            return push(vm, luma_bool(luma_truthy(a)), in->line) ? 0 : 70;
        case LUMA_OP_ADD: case LUMA_OP_SUBTRACT: case LUMA_OP_MULTIPLY:
        case LUMA_OP_DIVIDE: case LUMA_OP_REMAINDER: case LUMA_OP_POWER:
            if (!pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            if (in->opcode==LUMA_OP_ADD && a.type==LUMA_STRING && b.type==LUMA_STRING) {
                result=luma_string_concat(vm->runtime,a,b);
                if (luma_runtime_error(vm->runtime)) return vm_error(vm,in->line,luma_runtime_error(vm->runtime));
                return push(vm,result,in->line) ? 0 : 70;
            }
            if (in->opcode==LUMA_OP_ADD && a.type==LUMA_LIST && b.type==LUMA_LIST) {
                result=luma_list_concat(vm->runtime,a,b);
                if (luma_runtime_error(vm->runtime)) return vm_error(vm,in->line,luma_runtime_error(vm->runtime));
                return push(vm,result,in->line) ? 0 : 70;
            }
            if (!number_value(vm, a, &x, in->line) ||
                !number_value(vm, b, &y, in->line)) return 70;
            if (in->opcode == LUMA_OP_DIVIDE && y == 0.0)
                return vm_error(vm, in->line, "division by zero");
            if (in->opcode == LUMA_OP_REMAINDER && y == 0.0)
                return vm_error(vm, in->line, "remainder by zero");
            switch (in->opcode) {
                case LUMA_OP_ADD: x += y; break;
                case LUMA_OP_SUBTRACT: x -= y; break;
                case LUMA_OP_MULTIPLY: x *= y; break;
                case LUMA_OP_DIVIDE: x /= y; break;
                case LUMA_OP_REMAINDER: x = fmod(x, y); break;
                case LUMA_OP_POWER: x = pow(x, y); break;
                default: break;
            }
            if (!isfinite(x)) return vm_error(vm, in->line, "numeric result is not finite");
            return push(vm, luma_number(x), in->line) ? 0 : 70;
        case LUMA_OP_EQUAL: case LUMA_OP_NOT_EQUAL:
            if (!pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            boolean = luma_equal(a, b);
            if (in->opcode == LUMA_OP_NOT_EQUAL) boolean = !boolean;
            return push(vm, luma_bool(boolean), in->line) ? 0 : 70;
        case LUMA_OP_LESS: case LUMA_OP_LESS_EQUAL:
        case LUMA_OP_GREATER: case LUMA_OP_GREATER_EQUAL:
            if (!pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            if (!compare_values(vm, a, b, in->opcode, &boolean, in->line)) return 70;
            return push(vm, luma_bool(boolean), in->line) ? 0 : 70;
        case LUMA_OP_AND: case LUMA_OP_OR:
            if (!pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            boolean = in->opcode == LUMA_OP_AND
                ? (luma_truthy(a) && luma_truthy(b))
                : (luma_truthy(a) || luma_truthy(b));
            return push(vm, luma_bool(boolean), in->line) ? 0 : 70;
        case LUMA_OP_PRINT:
            if (!pop(vm, &a, in->line)) return 70;
            if (a.type == LUMA_STRING) printf("%s\n", luma_string_data(a));
            else if (a.type == LUMA_NIL) puts("nil");
            else if (a.type == LUMA_BOOL) puts(a.as.boolean ? "true" : "false");
            else if (a.type == LUMA_NUMBER) printf("%.15g\n", a.as.number);
            else {
                result = luma_to_string(vm->runtime, a);
                if (luma_runtime_error(vm->runtime)) return 70;
                printf("%s\n", luma_string_data(result));
            }
            return 0;
        case LUMA_OP_GET_PROPERTY:
            if (!pop(vm, &a, in->line)) return 70;
            if (a.type == LUMA_LIST && in->text && strcmp(in->text, "length") == 0)
                result = luma_number((double)luma_list_length(a));
            else if (a.type == LUMA_STRING && in->text && strcmp(in->text, "length") == 0)
                result = luma_number((double)luma_string_length(a));
            else if (!luma_object_get(vm->runtime, a, in->text, &result))
                return vm_error(vm, in->line, "property not found in native VM");
            return push(vm, result, in->line) ? 0 : 70;
        case LUMA_OP_NEW_LIST:
            result = luma_list(vm->runtime);
            if (result.type != LUMA_LIST) return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return push(vm, result, in->line) ? 0 : 70;
        case LUMA_OP_LIST_APPEND:
            if (!peek(vm, 0, &b, in->line) || !peek(vm, 1, &a, in->line)) return 70;
            if (a.type != LUMA_LIST || !luma_list_push(vm->runtime, a, b))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime) ? luma_runtime_error(vm->runtime) : "list append requires a list");
            if (!pop(vm, &b, in->line)) return 70;
            return 0;
        case LUMA_OP_NEW_OBJECT:
            result = luma_object(vm->runtime);
            if (result.type != LUMA_OBJECT) return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return push(vm, result, in->line) ? 0 : 70;
        case LUMA_OP_SET_PROPERTY:
            if (!peek(vm, 0, &b, in->line) || !peek(vm, 1, &a, in->line)) return 70;
            if (a.type != LUMA_OBJECT || !luma_object_set(vm->runtime, a, in->text, b))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime) ? luma_runtime_error(vm->runtime) : "property assignment requires an object");
            if (!pop(vm, &b, in->line)) return 70;
            return 0;
        case LUMA_OP_GET_INDEX: {
            if (!pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            if (a.type == LUMA_LIST) {
                size_t index = 0;
                if (!list_index(vm, b, a, &index, in->line) ||
                    !luma_list_get(vm->runtime, a, index, &result))
                    return vm_error(vm, in->line, luma_runtime_error(vm->runtime) ? luma_runtime_error(vm->runtime) : "list index out of bounds");
            } else if (a.type == LUMA_STRING && b.type == LUMA_NUMBER) {
                if (!luma_string_index(vm->runtime,a,b.as.number,&result))
                    return vm_error(vm,in->line,luma_runtime_error(vm->runtime));
            } else if (a.type == LUMA_OBJECT && b.type == LUMA_STRING) {
                if (!luma_object_get(vm->runtime, a, luma_string_data(b), &result))
                    return vm_error(vm, in->line, "object key not found");
            } else {
                return vm_error(vm, in->line, "native indexing requires a list/integer, string/integer, or object/string pair");
            }
            return push(vm, result, in->line) ? 0 : 70;
        }
        case LUMA_OP_SET_INDEX: {
            if (!peek(vm, 0, &result, in->line) ||
                !peek(vm, 1, &b, in->line) ||
                !peek(vm, 2, &a, in->line)) return 70;
            bool ok = false;
            if (a.type == LUMA_LIST) {
                size_t index = 0;
                ok = list_index(vm, b, a, &index, in->line) &&
                     luma_list_set(vm->runtime, a, index, result);
            } else if (a.type == LUMA_OBJECT && b.type == LUMA_STRING) {
                ok = luma_object_set(vm->runtime, a, luma_string_data(b), result);
            } else {
                return vm_error(vm, in->line, "native indexed assignment requires a list/integer or object/string pair");
            }
            if (!ok) return vm_error(vm, in->line, luma_runtime_error(vm->runtime) ? luma_runtime_error(vm->runtime) : "indexed assignment failed");
            if (!pop(vm, &result, in->line) || !pop(vm, &b, in->line) || !pop(vm, &a, in->line)) return 70;
            return 0;
        }
        case LUMA_OP_CALL: {
            size_t argc = (size_t)in->operand;
            if (argc > vm->stack_size || vm->stack_size - argc < 1)
                return vm_error(vm, in->line, "invalid call stack layout");
            size_t callee_index = vm->stack_size - argc - 1;
            LumaValue callee = vm->stack[callee_index];
            if (callee.type == LUMA_FUNCTION) {
                size_t entry = 0, arity = 0;
                LumaValue closure = luma_nil();
                if (!luma_function_info(callee, &entry, &arity, &closure) ||
                    entry >= count || argc != arity)
                    return vm_error(vm, in->line, "invalid function value or argument count");
                if (vm->frame_count >= LUMA_VM_MAX_FRAMES)
                    return vm_error(vm, in->line, "maximum native function call depth exceeded");
                LumaVMFrame *frame = &vm->frames[vm->frame_count];
                memset(frame, 0, sizeof(*frame));
                frame->return_ip = *ip + 1;
                frame->args_base = callee_index;
                frame->argc = argc;
                frame->locals = luma_object(vm->runtime);
                if (frame->locals.type != LUMA_OBJECT ||
                    !luma_object_set(vm->runtime, frame->locals, LUMA_ENV_PARENT_KEY, closure) ||
                    !luma_root_push(vm->runtime, &frame->locals))
                    return vm_error(vm, in->line, "unable to allocate or root function environment");
                if (argc) memmove(&vm->stack[callee_index], &vm->stack[callee_index + 1],
                                  argc * sizeof(LumaValue));
                vm->stack[--vm->stack_size] = luma_nil();
                vm->frame_count++;
                *ip = entry;
                return 2;
            }
            LumaValue call_result = luma_nil();
            if (!luma_call(vm->runtime, callee, argc ? &vm->stack[callee_index + 1] : NULL,
                           argc, &call_result))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            for (size_t i = callee_index; i < vm->stack_size; i++)
                vm->stack[i] = luma_nil();
            vm->stack_size = callee_index;
            return push(vm, call_result, in->line) ? 0 : 70;
        }
        case LUMA_OP_MAKE_FUNCTION: {
            if (in->operand < 0 || (size_t)in->operand >= count ||
                !isfinite(in->number) || in->number < 0 ||
                floor(in->number) != in->number)
                return vm_error(vm, in->line, "invalid function entry or arity");
            result = luma_function_new(vm->runtime, (size_t)in->operand,
                                       (size_t)in->number, *active_locals(vm));
            if (result.type != LUMA_FUNCTION)
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return push(vm, result, in->line) ? 0 : 70;
        }
        case LUMA_OP_CALL_USER: {
            if (in->operand < 0 || (size_t)in->operand >= count)
                return vm_error(vm, in->line, "function entry is outside bytecode");
            if (vm->frame_count >= LUMA_VM_MAX_FRAMES)
                return vm_error(vm, in->line, "maximum native function call depth exceeded");
            if (!isfinite(in->number) || in->number < 0 ||
                in->number > (double)LUMA_VM_MAX_STACK || floor(in->number) != in->number)
                return vm_error(vm, in->line, "invalid user-function argument count");
            size_t argc = (size_t)in->number;
            if (argc > vm->stack_size)
                return vm_error(vm, in->line, "invalid user-function argument layout");
            LumaVMFrame *frame = &vm->frames[vm->frame_count];
            memset(frame, 0, sizeof(*frame));
            frame->return_ip = *ip + 1;
            frame->args_base = vm->stack_size - argc;
            frame->argc = argc;
            frame->locals = luma_object(vm->runtime);
            if (frame->locals.type != LUMA_OBJECT || !luma_root_push(vm->runtime, &frame->locals))
                return vm_error(vm, in->line, "unable to allocate or root function locals");
            vm->frame_count++;
            *ip = (size_t)in->operand;
            return 2;
        }
        case LUMA_OP_CHECK_ARITY:
            if (!vm->frame_count || vm->frames[vm->frame_count - 1].argc != (size_t)in->operand)
                return vm_error(vm, in->line, "incorrect number of function arguments");
            return 0;
        case LUMA_OP_BIND_ARG: {
            if (!vm->frame_count || in->operand < 0)
                return vm_error(vm, in->line, "invalid function argument binding");
            LumaVMFrame *frame = &vm->frames[vm->frame_count - 1];
            if ((size_t)in->operand >= frame->argc)
                return vm_error(vm, in->line, "function argument index is out of range");
            a = vm->stack[frame->args_base + (size_t)in->operand];
            if (!luma_object_set(vm->runtime, frame->locals, in->text, a))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return 0;
        }
        case LUMA_OP_ENTER_FUNCTION: {
            if (!vm->frame_count) return vm_error(vm, in->line, "function entry without a call frame");
            LumaVMFrame *frame = &vm->frames[vm->frame_count - 1];
            for (size_t i = frame->args_base; i < vm->stack_size; i++) vm->stack[i] = luma_nil();
            vm->stack_size = frame->args_base;
            return 0;
        }
        case LUMA_OP_RETURN: {
            if (!vm->frame_count) return vm_error(vm, in->line, "return outside a function");
            LumaVMFrame *frame = &vm->frames[vm->frame_count - 1];
            LumaValue returned = luma_nil();
            if (in->operand && !pop(vm, &returned, in->line)) return 70;
            size_t return_ip = frame->return_ip;
            size_t args_base = frame->args_base;
            for (size_t i = args_base; i < vm->stack_size; i++) vm->stack[i] = luma_nil();
            vm->stack_size = args_base;
            vm->frame_count--;
            luma_root_pop(vm->runtime, 1);
            *ip = return_ip;
            return push(vm, returned, in->line) ? 2 : 70;
        }
        case LUMA_OP_JUMP:
            if (in->operand < 0 || (size_t)in->operand >= count)
                return vm_error(vm, in->line, "jump target is outside bytecode");
            *ip = (size_t)in->operand;
            return 2;
        case LUMA_OP_JUMP_IF_FALSE:
            if (!pop(vm, &a, in->line)) return 70;
            if (!luma_truthy(a)) {
                if (in->operand < 0 || (size_t)in->operand >= count)
                    return vm_error(vm, in->line, "conditional jump target is outside bytecode");
                *ip = (size_t)in->operand;
                return 2;
            }
            return 0;
        case LUMA_OP_LOOP_RESET:
            if (in->operand < 0 || (unsigned)in->operand >= LUMA_VM_MAX_LOOP_SLOTS)
                return vm_error(vm, in->line, "loop counter slot is out of range");
            active_loop_counts(vm)[in->operand] = 0;
            return 0;
        case LUMA_OP_LOOP_GUARD:
            if (in->operand < 0 || (unsigned)in->operand >= LUMA_VM_MAX_LOOP_SLOTS)
                return vm_error(vm, in->line, "loop counter slot is out of range");
            if (++active_loop_counts(vm)[in->operand] > 1000000)
                return vm_error(vm, in->line, "loop exceeded 1000000 iterations");
            return 0;
        case LUMA_OP_REPEAT_INIT:
            if (!pop(vm, &a, in->line) || !number_value(vm, a, &x, in->line)) return 70;
            if (!isfinite(x) || x < 0 || x > 1000000 || floor(x) != x)
                return vm_error(vm, in->line, "repeat count must be an integer from 0 to 1000000");
            if (!luma_object_set(vm->runtime, *active_locals(vm), in->text, luma_number(x)))
                return vm_error(vm, in->line, luma_runtime_error(vm->runtime));
            return 0;
        case LUMA_OP_REPEAT_TEST:
            if (!luma_object_get(vm->runtime, *active_locals(vm), in->text, &a))
                return vm_error(vm, in->line, "invalid repeat counter");
            return push(vm, luma_bool(a.type == LUMA_NUMBER && a.as.number > 0), in->line) ? 0 : 70;
        case LUMA_OP_REPEAT_DECREMENT:
            if (!luma_object_get(vm->runtime, *active_locals(vm), in->text, &a) ||
                a.type != LUMA_NUMBER || a.as.number <= 0)
                return vm_error(vm, in->line, "invalid repeat counter state");
            return luma_object_set(vm->runtime, *active_locals(vm), in->text,
                                   luma_number(a.as.number - 1)) ? 0 :
                   vm_error(vm, in->line, luma_runtime_error(vm->runtime));
    }
    return vm_error(vm, in->line, "unknown native VM opcode");
}

int luma_vm_execute(LumaRuntime *runtime, const LumaInstruction *instructions,
                    size_t instruction_count) {
    if (!runtime) return 70;
    luma_runtime_clear_error(runtime);
    if (!instructions || instruction_count == 0) {
        luma_runtime_set_error(runtime, "invalid native VM execution request");
        return 70;
    }
    char verification_error[256];
    if (luma_vm_verify(instructions, instruction_count,
                       verification_error, sizeof(verification_error)) != 0) {
        luma_runtime_set_error(runtime, verification_error);
        return 70;
    }
    LumaVM vm;
    memset(&vm, 0, sizeof(vm));
    vm.runtime = runtime;
    vm.stack_capacity = LUMA_VM_MAX_STACK;
    vm.stack = (LumaValue *)calloc(vm.stack_capacity, sizeof(LumaValue));
    if (!vm.stack) {
        luma_runtime_set_error(runtime, "out of memory allocating native VM stack");
        return 70;
    }
    for (size_t i = 0; i < vm.stack_capacity; i++) vm.stack[i] = luma_nil();
    vm.globals = luma_object(runtime);
    if (vm.globals.type != LUMA_OBJECT || !luma_root_push(runtime, &vm.globals)) {
        free(vm.stack);
        luma_runtime_set_error(runtime, "unable to initialize native VM globals");
        return 70;
    }
    if (!luma_stdlib_install(runtime, vm.globals)) {
        if (!luma_runtime_error(runtime))
            luma_runtime_set_error(runtime, "unable to install native standard library");
        luma_root_pop(runtime, 1);
        free(vm.stack);
        return 70;
    }
    vm.root_base = luma_root_count(runtime);
    for (size_t i = 0; i < vm.stack_capacity; i++) {
        if (!luma_root_push(runtime, &vm.stack[i])) {
            luma_root_pop(runtime, luma_root_count(runtime) - vm.root_base + 1);
            free(vm.stack);
            luma_runtime_set_error(runtime, "unable to root native VM stack");
            return 70;
        }
    }

    int status = 0;
    size_t ip = 0;
    while (ip < instruction_count) {
        int step = execute_one(&vm, instructions, instruction_count, &ip);
        if (step == 1) break;
        if (step == 70) { status = 70; break; }
        if (step != 2) ip++;
    }
    if (status == 0 && luma_runtime_error(runtime)) status = 70;
    luma_root_pop(runtime, vm.frame_count);
    luma_root_pop(runtime, vm.stack_capacity + 1);
    free(vm.stack);
    return status;
}
