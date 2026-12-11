#ifndef LUMA_VM_H
#define LUMA_VM_H

#include "luma_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define LUMA_VM_ABI_VERSION 2u
#define LUMA_VM_MAX_STACK 4096u
#define LUMA_VM_MAX_LOOP_SLOTS 128u
#define LUMA_VM_MAX_FRAMES 256u

typedef enum {
    LUMA_OP_HALT = 0,
    LUMA_OP_PUSH_NIL, LUMA_OP_PUSH_BOOL, LUMA_OP_PUSH_NUMBER, LUMA_OP_PUSH_STRING,
    LUMA_OP_DEFINE, LUMA_OP_LOAD, LUMA_OP_STORE, LUMA_OP_POP,
    LUMA_OP_DEFINE_LOCAL, LUMA_OP_LOAD_LOCAL, LUMA_OP_STORE_LOCAL,
    LUMA_OP_CALL_USER, LUMA_OP_CHECK_ARITY, LUMA_OP_BIND_ARG,
    LUMA_OP_ENTER_FUNCTION, LUMA_OP_RETURN,
    LUMA_OP_NEGATE, LUMA_OP_NOT, LUMA_OP_TO_BOOL,
    LUMA_OP_ADD, LUMA_OP_SUBTRACT, LUMA_OP_MULTIPLY, LUMA_OP_DIVIDE,
    LUMA_OP_REMAINDER, LUMA_OP_POWER,
    LUMA_OP_EQUAL, LUMA_OP_NOT_EQUAL, LUMA_OP_LESS, LUMA_OP_LESS_EQUAL,
    LUMA_OP_GREATER, LUMA_OP_GREATER_EQUAL, LUMA_OP_AND, LUMA_OP_OR,
    LUMA_OP_PRINT, LUMA_OP_GET_PROPERTY, LUMA_OP_CALL,
    LUMA_OP_JUMP, LUMA_OP_JUMP_IF_FALSE,
    LUMA_OP_LOOP_RESET, LUMA_OP_LOOP_GUARD,
    LUMA_OP_REPEAT_INIT, LUMA_OP_REPEAT_TEST, LUMA_OP_REPEAT_DECREMENT,
    LUMA_OP_NEW_LIST, LUMA_OP_LIST_APPEND, LUMA_OP_NEW_OBJECT,
    LUMA_OP_SET_PROPERTY, LUMA_OP_GET_INDEX, LUMA_OP_SET_INDEX,
    LUMA_OP_MAKE_FUNCTION
} LumaOpcode;

typedef struct {
    LumaOpcode opcode;
    int operand;
    double number;
    const char *text;
    size_t text_length;
    int line;
} LumaInstruction;

/* Execute verified, compiler-emitted bytecode in an existing host runtime.
 * The caller may register trusted native plugins before execution. */
int luma_vm_verify(const LumaInstruction *instructions, size_t instruction_count,
                  char *error_buffer, size_t error_buffer_size);

int luma_vm_execute(LumaRuntime *runtime,
                    const LumaInstruction *instructions,
                    size_t instruction_count);

#ifdef __cplusplus
}
#endif
#endif
