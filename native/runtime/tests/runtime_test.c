#include "luma_runtime.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static LumaValue collect_and_return(LumaRuntime *rt, const LumaValue *args, size_t count) {
    assert(count == 1);
    luma_runtime_collect(rt);
    return args[0];
}

int main(void) {
    LumaRuntime *rt=luma_runtime_new(); assert(rt);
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
    assert(luma_runtime_object_count(rt)==3);

    /* Native-call arguments must remain GC roots for the full callback. */
    LumaValue unrooted=luma_string(rt,"survives call");
    LumaValue echo=luma_native(collect_and_return), echoed=luma_nil();
    assert(luma_call(rt,echo,&unrooted,1,&echoed));
    assert(echoed.type==LUMA_STRING);
    assert(luma_root_push(rt,&echoed));
    luma_runtime_clear_error(rt);
    luma_root_pop(rt,4);
    luma_runtime_collect(rt);
    assert(luma_runtime_object_count(rt)==0);
    assert(luma_runtime_heap_bytes(rt)==0);
    luma_runtime_free(rt);
    puts("native runtime tests passed");
    return 0;
}
