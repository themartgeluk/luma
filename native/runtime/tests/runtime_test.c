#include "luma_runtime.h"
#include "luma_vm.h"
#include "luma_stdlib.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static LumaValue collect_and_return(LumaRuntime *rt, const LumaValue *args, size_t count) {
    assert(count == 1);
    luma_runtime_collect(rt);
    return args[0];
}

static LumaValue plugin_add(LumaRuntime *rt,const LumaValue *args,size_t count) {
    (void)rt;
    assert(count==2);
    assert(args[0].type==LUMA_NUMBER && args[1].type==LUMA_NUMBER);
    return luma_number(args[0].as.number+args[1].as.number);
}

static LumaValue plugin_sum(LumaRuntime *rt,const LumaValue *args,size_t count) {
    (void)rt;
    double total=0;
    for (size_t i=0;i<count;i++) {
        assert(args[i].type==LUMA_NUMBER);
        total+=args[i].as.number;
    }
    return luma_number(total);
}

static unsigned fuzz_next(unsigned *state) {
    *state = *state * 1664525u + 1013904223u;
    return *state;
}

static bool sample_plugin_init(const LumaPluginAPI *api) {
    if (!api || api->api_version!=LUMA_PLUGIN_API_VERSION ||
        api->struct_size<(uint32_t)sizeof(LumaPluginAPI) || !api->runtime) return false;
    return api->register_function(api->runtime,"math_tools","add",plugin_add,2,2,"math.add");
}

int main(void) {
    LumaRuntime *rt=luma_runtime_new(); assert(rt);

    /* Hostile lengths must fail before size arithmetic or source reads. */
    LumaValue oversized = luma_string_n(rt, "x", SIZE_MAX-1);
    assert(oversized.type == LUMA_NIL);
    assert(strstr(luma_runtime_error(rt), "too large") != NULL);
    luma_runtime_clear_error(rt);
    LumaValue dummy = luma_nil(), ignored = luma_nil();
    size_t oversized_count = SIZE_MAX / sizeof(LumaValue) + 1;
    assert(!luma_call(rt, luma_native(collect_and_return), &dummy,
                      oversized_count, &ignored));
    assert(strstr(luma_runtime_error(rt), "too many arguments") != NULL);
    luma_runtime_clear_error(rt);
    LumaValue text=luma_string(rt,"hello");
    assert(strcmp(luma_type_name(text),"string")==0);
    LumaValue list=luma_list(rt);
    assert(luma_root_push(rt,&list));
    assert(luma_root_push(rt,&text));
    assert(luma_list_push(rt,list,luma_number(42)));
    assert(luma_list_push(rt,list,text));
    assert(luma_list_length(list)==2);
    LumaValue item=luma_nil();
    assert(luma_list_get(rt,list,0,&item) && item.type==LUMA_NUMBER && item.as.number==42);
    LumaValue map=luma_object(rt);
    assert(luma_root_push(rt,&map));
    assert(luma_object_set(rt,map,"message",text));
    assert(luma_object_set(rt,map,"count",luma_number(2)));
    assert(luma_object_length(map)==2);
    assert(luma_object_get(rt,map,"message",&item) && luma_equal(item,text));
    assert(luma_truthy(list) && !luma_truthy(luma_nil()));
    assert(luma_runtime_object_count(rt)==4);

    /* Native core builtins share the public LumaNativeFn calling convention. */
    size_t builtin_root_base = luma_root_count(rt);
    LumaValue globals = luma_object(rt), builtin = luma_nil(), builtin_result = luma_nil();
    assert(globals.type == LUMA_OBJECT && luma_root_push(rt, &globals));
    assert(luma_stdlib_install(rt, globals));
    assert(luma_object_get(rt, globals, "type", &builtin));
    LumaValue type_args[1] = {list};
    assert(luma_call(rt, builtin, type_args, 1, &builtin_result));
    assert(builtin_result.type == LUMA_STRING);
    assert(strcmp(luma_string_data(builtin_result), "list") == 0);

    assert(luma_object_get(rt, globals, "length", &builtin));
    assert(luma_call(rt, builtin, type_args, 1, &builtin_result));
    assert(builtin_result.type == LUMA_NUMBER && builtin_result.as.number == 2);

    assert(luma_object_get(rt, globals, "number", &builtin));
    LumaValue numeric_text = luma_string(rt, "42.5");
    assert(luma_root_push(rt, &numeric_text));
    assert(luma_call(rt, builtin, &numeric_text, 1, &builtin_result));
    assert(luma_string_byte_length(numeric_text) == 4);
    assert(builtin_result.type == LUMA_NUMBER && builtin_result.as.number == 42.5);
    luma_root_pop(rt, 1);

    LumaValue embedded_nul = luma_string_n(rt, "42\\0junk", 7);
    assert(embedded_nul.type == LUMA_STRING);
    assert(luma_string_byte_length(embedded_nul) == 7);
    assert(luma_root_push(rt, &embedded_nul));
    assert(!luma_call(rt, builtin, &embedded_nul, 1, &builtin_result));
    assert(strstr(luma_runtime_error(rt), "Cannot convert string") != NULL);
    luma_runtime_clear_error(rt);
    luma_root_pop(rt, 1);

    assert(luma_object_get(rt, globals, "range", &builtin));
    LumaValue range_args[3] = {luma_number(1), luma_number(6), luma_number(2)};
    assert(luma_call(rt, builtin, range_args, 3, &builtin_result));
    assert(builtin_result.type == LUMA_LIST && luma_root_push(rt, &builtin_result));
    assert(luma_list_length(builtin_result) == 3);
    assert(luma_list_get(rt, builtin_result, 2, &item));
    assert(item.type == LUMA_NUMBER && item.as.number == 5);

    assert(luma_object_get(rt, globals, "clock", &builtin));
    assert(luma_call(rt, builtin, NULL, 0, &builtin_result));
    assert(builtin_result.type == LUMA_NUMBER && isfinite(builtin_result.as.number));

    assert(!luma_call(rt, builtin, range_args, 1, &builtin_result));
    assert(strstr(luma_runtime_error(rt), "clock() expects 0 argument(s)") != NULL);
    luma_runtime_clear_error(rt);
    luma_root_pop(rt, luma_root_count(rt) - builtin_root_base);
    luma_runtime_collect(rt);
    assert(luma_runtime_object_count(rt) == 4);

    /* The native plugin ABI registers explicit host callbacks, not shared-library code. */
    assert(luma_runtime_grant_capability(rt,"math.add"));
    assert(luma_runtime_has_capability(rt,"math.add"));
    LumaPluginAPI plugin_api=luma_plugin_api(rt);
    assert(plugin_api.api_version==LUMA_PLUGIN_API_VERSION);
    assert(sample_plugin_init(&plugin_api));
    assert(plugin_api.register_function(rt,"math_tools","sum",plugin_sum,0,LUMA_PLUGIN_ARITY_UNBOUNDED,NULL));
    LumaValue plugins=luma_runtime_plugins(rt),math_namespace=luma_nil(),add=luma_nil(),sum_fn=luma_nil();
    assert(luma_object_get(rt,plugins,"math_tools",&math_namespace));
    assert(luma_object_get(rt,math_namespace,"add",&add));
    assert(add.type==LUMA_PLUGIN_FUNCTION);
    assert(strcmp(luma_type_name(add),"function")==0);
    LumaValue add_args[2]={luma_number(19),luma_number(23)},sum=luma_nil();
    assert(luma_call(rt,add,add_args,2,&sum));
    assert(sum.type==LUMA_NUMBER && sum.as.number==42);
    assert(luma_object_get(rt,math_namespace,"sum",&sum_fn));
    LumaValue sum_args[3]={luma_number(1),luma_number(2),luma_number(3)};
    assert(luma_call(rt,sum_fn,sum_args,3,&sum));
    assert(sum.type==LUMA_NUMBER && sum.as.number==6);
    luma_runtime_clear_error(rt);
    assert(!luma_call(rt,add,add_args,1,&sum));
    assert(strstr(luma_runtime_error(rt),"invalid number of arguments")!=NULL);
    luma_runtime_clear_error(rt);
    assert(luma_runtime_revoke_capability(rt,"math.add"));
    assert(!luma_runtime_has_capability(rt,"math.add"));
    assert(!luma_call(rt,add,add_args,2,&sum));
    assert(strstr(luma_runtime_error(rt),"revoked")!=NULL);
    luma_runtime_clear_error(rt);
    assert(!plugin_api.register_function(rt,"untrusted","run",plugin_add,2,2,"filesystem.write"));
    luma_runtime_clear_error(rt);
    assert(!plugin_api.register_function(rt,"math_tools","add",plugin_add,2,2,NULL));
    luma_runtime_clear_error(rt);
    assert(luma_runtime_grant_capability(rt,"math.add"));
    assert(luma_runtime_seal_plugins(rt));
    assert(!luma_object_set(rt,plugins,"other",luma_object(rt)));
    assert(strstr(luma_runtime_error(rt),"read-only")!=NULL);
    luma_runtime_clear_error(rt);
    assert(!luma_object_set(rt,math_namespace,"replace",luma_nil()));
    assert(strstr(luma_runtime_error(rt),"read-only")!=NULL);
    luma_runtime_clear_error(rt);
    assert(luma_runtime_seal_plugins(rt));
    assert(!plugin_api.register_function(rt,"late_plugin","run",plugin_add,0,2,NULL));
    luma_runtime_clear_error(rt);

    /* Compiler-style bytecode can call a host-registered native plugin. */
    const LumaInstruction plugin_program[] = {
        {LUMA_OP_LOAD,0,0.0,"plugins",7,1},
        {LUMA_OP_GET_PROPERTY,0,0.0,"math_tools",10,1},
        {LUMA_OP_GET_PROPERTY,0,0.0,"add",3,1},
        {LUMA_OP_PUSH_NUMBER,0,19.0,NULL,0,1},
        {LUMA_OP_PUSH_NUMBER,0,23.0,NULL,0,1},
        {LUMA_OP_CALL,2,0.0,NULL,0,1},
        {LUMA_OP_PRINT,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    char verify_message[256];
    assert(luma_vm_verify(plugin_program,
                          sizeof(plugin_program)/sizeof(plugin_program[0]),
                          verify_message,sizeof(verify_message))==0);

    const LumaInstruction invalid_opcode[] = {
        {(LumaOpcode)999,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(invalid_opcode,2,verify_message,sizeof(verify_message))!=0);
    assert(strstr(verify_message,"unknown opcode")!=NULL);
    assert(luma_vm_execute(rt,invalid_opcode,2)==70);
    assert(strstr(luma_runtime_error(rt),"unknown opcode")!=NULL);
    luma_runtime_clear_error(rt);

    const LumaInstruction invalid_jump[] = {
        {LUMA_OP_JUMP,99,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(invalid_jump,2,verify_message,sizeof(verify_message))!=0);
    assert(strstr(verify_message,"target is outside bytecode")!=NULL);

    const LumaInstruction invalid_function[] = {
        {LUMA_OP_MAKE_FUNCTION,1,1.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(invalid_function,2,verify_message,sizeof(verify_message))!=0);
    assert(strstr(verify_message,"invalid arity or entry prologue")!=NULL);

    const LumaInstruction invalid_text[] = {
        {LUMA_OP_LOAD,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(invalid_text,2,verify_message,sizeof(verify_message))!=0);
    assert(strstr(verify_message,"text operand is missing")!=NULL);

    const LumaInstruction valid_empty_string[] = {
        {LUMA_OP_PUSH_STRING,0,0.0,"",0,1},
        {LUMA_OP_POP,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(valid_empty_string,3,verify_message,sizeof(verify_message))==0);

    /* Stack verifier rejects reachable underflow and inconsistent branch merges. */
    const LumaInstruction stack_underflow[] = {
        {LUMA_OP_POP,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(stack_underflow,2,verify_message,
                          sizeof(verify_message))!=0);
    assert(strstr(verify_message,"stack underflow")!=NULL);
    assert(luma_vm_execute(rt,stack_underflow,2)==70);
    assert(strstr(luma_runtime_error(rt),"stack underflow")!=NULL);
    luma_runtime_clear_error(rt);

    const LumaInstruction inconsistent_merge[] = {
        {LUMA_OP_PUSH_BOOL,1,0.0,NULL,0,1},
        {LUMA_OP_JUMP_IF_FALSE,4,0.0,NULL,0,1},
        {LUMA_OP_PUSH_NUMBER,0,1.0,NULL,0,1},
        {LUMA_OP_JUMP,5,0.0,NULL,0,1},
        {LUMA_OP_JUMP,5,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(inconsistent_merge,6,verify_message,
                          sizeof(verify_message))!=0);
    assert(strstr(verify_message,"inconsistent operand stack depth")!=NULL);

    const LumaInstruction valid_branch[] = {
        {LUMA_OP_PUSH_BOOL,1,0.0,NULL,0,1},
        {LUMA_OP_JUMP_IF_FALSE,4,0.0,NULL,0,1},
        {LUMA_OP_PUSH_NUMBER,0,1.0,NULL,0,1},
        {LUMA_OP_JUMP,5,0.0,NULL,0,1},
        {LUMA_OP_PUSH_NUMBER,0,2.0,NULL,0,1},
        {LUMA_OP_PRINT,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1}
    };
    assert(luma_vm_verify(valid_branch,7,verify_message,
                          sizeof(verify_message))==0);

    /* Deterministic malformed-bytecode smoke fuzz: verifier must fail closed,
       never crash, and never read outside these bounded instruction arrays. */
    unsigned fuzz_state = 0x4c554d41u;
    static const char fuzz_text[] = "fuzz";
    for (size_t sample = 0; sample < 2000; sample++) {
        LumaInstruction fuzz_code[12];
        size_t fuzz_count = 1u + (fuzz_next(&fuzz_state) % 12u);
        for (size_t j = 0; j < fuzz_count; j++) {
            unsigned r = fuzz_next(&fuzz_state);
            fuzz_code[j].opcode = (LumaOpcode)(r % ((unsigned)LUMA_OP_MAKE_FUNCTION + 1u));
            fuzz_code[j].operand = (int)(fuzz_next(&fuzz_state) % (fuzz_count + 4u)) - 2;
            fuzz_code[j].number = (double)(fuzz_next(&fuzz_state) % 8u);
            fuzz_code[j].text = fuzz_text;
            fuzz_code[j].text_length = (size_t)(fuzz_next(&fuzz_state) % 5u);
            fuzz_code[j].line = (int)(fuzz_next(&fuzz_state) % 100u);
        }
        fuzz_code[fuzz_count - 1].opcode = LUMA_OP_HALT;
        (void)luma_vm_verify(fuzz_code, fuzz_count, verify_message,
                             sizeof(verify_message));
    }

    const LumaInstruction invalid_function_prologue[] = {
        {LUMA_OP_MAKE_FUNCTION,1,1.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1},
        {LUMA_OP_CHECK_ARITY,1,0.0,NULL,0,2},
        {LUMA_OP_ENTER_FUNCTION,0,0.0,NULL,0,2},
        {LUMA_OP_RETURN,0,0.0,NULL,0,2}
    };
    assert(luma_vm_verify(invalid_function_prologue,5,verify_message,
                          sizeof(verify_message))!=0);
    assert(strstr(verify_message,"entry prologue")!=NULL);

    assert(luma_vm_execute(rt,plugin_program,
                           sizeof(plugin_program)/sizeof(plugin_program[0]))==0);
    luma_runtime_clear_error(rt);

    /* Native-call arguments must remain GC roots for the full callback. */
    LumaValue unrooted=luma_string(rt,"survives call");
    LumaValue echo=luma_native(collect_and_return), echoed=luma_nil();
    assert(luma_call(rt,echo,&unrooted,1,&echoed));
    assert(echoed.type==LUMA_STRING);
    assert(luma_root_push(rt,&echoed));
    luma_runtime_clear_error(rt);
    luma_root_pop(rt,4);
    luma_runtime_collect(rt);
    assert(luma_runtime_object_count(rt)==2); /* persistent plugin root + namespace */
    assert(luma_runtime_heap_bytes(rt)>0);

    /* Function objects retain lexical environments through GC and release them
       when the last function reference disappears. */
    LumaValue closure=luma_object(rt),function_value=luma_nil(),captured=luma_nil();
    assert(closure.type==LUMA_OBJECT);
    assert(luma_object_set(rt,closure,"captured",luma_number(42)));
    function_value=luma_function_new(rt,17,1,closure);
    assert(function_value.type==LUMA_FUNCTION);
    assert(strcmp(luma_type_name(function_value),"function")==0);
    assert(luma_root_push(rt,&function_value));
    luma_runtime_collect(rt);
    size_t entry=0,arity=0;
    assert(luma_function_info(function_value,&entry,&arity,&captured));
    assert(entry==17 && arity==1 && captured.type==LUMA_OBJECT);
    assert(luma_object_get(rt,captured,"captured",&item));
    assert(item.type==LUMA_NUMBER && item.as.number==42);
    assert(!luma_function_info(add,NULL,NULL,NULL));
    luma_root_pop(rt,1);
    luma_runtime_collect(rt);
    assert(luma_runtime_object_count(rt)==2);

    /* VM execution must restore every frame/stack root after both success
       and an error raised two nested function frames deep. */
    const LumaInstruction failing_nested_call[] = {
        {LUMA_OP_MAKE_FUNCTION,6,0.0,NULL,0,1},
        {LUMA_OP_DEFINE,0,0.0,"fail",4,1},
        {LUMA_OP_LOAD,0,0.0,"fail",4,1},
        {LUMA_OP_CALL,0,0.0,NULL,0,1},
        {LUMA_OP_POP,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1},
        {LUMA_OP_CHECK_ARITY,0,0.0,NULL,0,2},
        {LUMA_OP_ENTER_FUNCTION,0,0.0,NULL,0,2},
        {LUMA_OP_MAKE_FUNCTION,14,0.0,NULL,0,3},
        {LUMA_OP_DEFINE_LOCAL,0,0.0,"inner",5,3},
        {LUMA_OP_LOAD_LOCAL,0,0.0,"inner",5,3},
        {LUMA_OP_CALL,0,0.0,NULL,0,3},
        {LUMA_OP_RETURN,1,0.0,NULL,0,3},
        {LUMA_OP_HALT,0,0.0,NULL,0,3},
        {LUMA_OP_CHECK_ARITY,0,0.0,NULL,0,4},
        {LUMA_OP_ENTER_FUNCTION,0,0.0,NULL,0,4},
        {LUMA_OP_PUSH_NUMBER,0,1.0,NULL,0,4},
        {LUMA_OP_PUSH_NUMBER,0,0.0,NULL,0,4},
        {LUMA_OP_DIVIDE,0,0.0,NULL,0,4},
        {LUMA_OP_RETURN,1,0.0,NULL,0,4}
    };
    size_t root_baseline = luma_root_count(rt);
    assert(luma_vm_execute(rt,failing_nested_call,
                           sizeof(failing_nested_call)/sizeof(failing_nested_call[0]))==70);
    assert(strstr(luma_runtime_error(rt),"division by zero")!=NULL);
    assert(luma_root_count(rt)==root_baseline);
    luma_runtime_clear_error(rt);

    const LumaInstruction succeeding_nested_call[] = {
        {LUMA_OP_MAKE_FUNCTION,6,0.0,NULL,0,1},
        {LUMA_OP_DEFINE,0,0.0,"answer",6,1},
        {LUMA_OP_LOAD,0,0.0,"answer",6,1},
        {LUMA_OP_CALL,0,0.0,NULL,0,1},
        {LUMA_OP_POP,0,0.0,NULL,0,1},
        {LUMA_OP_HALT,0,0.0,NULL,0,1},
        {LUMA_OP_CHECK_ARITY,0,0.0,NULL,0,2},
        {LUMA_OP_ENTER_FUNCTION,0,0.0,NULL,0,2},
        {LUMA_OP_PUSH_NUMBER,0,42.0,NULL,0,2},
        {LUMA_OP_RETURN,1,0.0,NULL,0,2}
    };
    assert(luma_vm_execute(rt,succeeding_nested_call,
                           sizeof(succeeding_nested_call)/sizeof(succeeding_nested_call[0]))==0);
    assert(luma_root_count(rt)==root_baseline);
    luma_runtime_clear_error(rt);
    luma_runtime_free(rt);
    puts("native runtime tests passed");
    return 0;
}
