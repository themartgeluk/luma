#include "luma_runtime.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum { OBJ_STRING, OBJ_LIST, OBJ_MAP, OBJ_FUNCTION } ObjectKind;

struct LumaPluginFunction {
    char *plugin_id;
    char *name;
    char *capability;
    LumaNativeFn callback;
    size_t minimum;
    size_t maximum;
    bool has_maximum;
    struct LumaPluginFunction *next;
};

typedef struct {
    char *key;
    LumaValue value;
    bool occupied;
} MapEntry;

struct LumaObject {
    ObjectKind kind;
    bool marked;
    bool frozen;
    size_t bytes;
    struct LumaObject *next;
    union {
        struct { char *data; size_t length; } string;
        struct { LumaValue *items; size_t length, capacity; } list;
        struct { MapEntry *entries; size_t length, capacity; } map;
        struct { size_t entry, arity; LumaValue closure; } function;
    } as;
};

struct LumaRuntime {
    unsigned call_depth;
    LumaObject *objects;
    LumaValue **roots;
    size_t root_count, root_capacity;
    size_t heap_bytes, object_count, next_collection;
    LumaValue plugins;
    bool plugins_sealed;
    char **capabilities;
    size_t capability_count, capability_capacity;
    LumaPluginFunction *plugin_functions;
    char error[512];
};

static LumaValue value_of(LumaType type) {
    LumaValue value;
    memset(&value, 0, sizeof(value));
    value.type = type;
    return value;
}

LumaValue luma_nil(void) { return value_of(LUMA_NIL); }
LumaValue luma_bool(bool x) { LumaValue v=value_of(LUMA_BOOL); v.as.boolean=x; return v; }
LumaValue luma_number(double x) { LumaValue v=value_of(LUMA_NUMBER); v.as.number=x; return v; }
LumaValue luma_native(LumaNativeFn fn) { LumaValue v=value_of(LUMA_NATIVE); v.as.native=fn; return v; }

static char *copy_text(const char *text) {
    size_t length = strlen(text);
    if (length == SIZE_MAX) return NULL;
    length++;
    char *copy = (char *)malloc(length);
    if (copy) memcpy(copy, text, length);
    return copy;
}

static bool valid_identifier(const char *text, bool allow_dash) {
    if (!text || text[0] < 'a' || text[0] > 'z') return false;
    size_t length = 0;
    for (; text[length]; length++) {
        char c = text[length];
        if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
              c == '_' || (allow_dash && c == '-'))) return false;
        if (length >= 63) return false;
    }
    return length > 0;
}

static bool valid_capability(const char *text) {
    if (!text || text[0] < 'a' || text[0] > 'z') return false;
    size_t length = 0;
    bool separator = false;
    for (; text[length]; length++) {
        char c = text[length];
        if (length >= 80) return false;
        if (c == '.' || c == '_' || c == '-') {
            if (separator || length == 0) return false;
            separator = true;
        } else if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
            separator = false;
        } else return false;
    }
    return length > 0 && !separator;
}

static bool reserve(void **ptr, size_t *capacity, size_t needed, size_t item_size) {
    if (item_size && needed > SIZE_MAX / item_size) return false;
    if (*capacity >= needed) return true;
    size_t next = *capacity ? *capacity : 8;
    while (next < needed) {
        if (next > SIZE_MAX / 2) return false;
        next *= 2;
    }
    if (item_size && next > SIZE_MAX / item_size) return false;
    void *memory = realloc(*ptr, next * item_size);
    if (!memory) return false;
    *ptr = memory; *capacity = next;
    return true;
}

LumaRuntime *luma_runtime_new(void) {
    LumaRuntime *rt=(LumaRuntime *)calloc(1,sizeof(*rt));
    if (!rt) return NULL;
    rt->next_collection=64u*1024u;
    rt->plugins=luma_object(rt);
    if (rt->plugins.type!=LUMA_OBJECT || !luma_root_push(rt,&rt->plugins)) {
        luma_runtime_free(rt);
        return NULL;
    }
    return rt;
}

static LumaObject *allocate_object(LumaRuntime *rt, ObjectKind kind, size_t bytes) {
    if (!rt) return NULL;
    if (bytes > SIZE_MAX - sizeof(LumaObject)) {
        luma_runtime_set_error(rt,"managed object is too large");
        return NULL;
    }
    size_t total_bytes = sizeof(LumaObject) + bytes;
    if (rt->heap_bytes > rt->next_collection ||
        total_bytes > rt->next_collection - rt->heap_bytes)
        luma_runtime_collect(rt);
    if (rt->heap_bytes > SIZE_MAX - total_bytes || rt->object_count == SIZE_MAX) {
        luma_runtime_set_error(rt,"managed heap size overflow");
        return NULL;
    }
    LumaObject *obj=(LumaObject *)calloc(1,sizeof(*obj));
    if (!obj) { luma_runtime_set_error(rt,"out of memory"); return NULL; }
    obj->kind=kind; obj->bytes=total_bytes;
    obj->next=rt->objects; rt->objects=obj;
    rt->heap_bytes+=total_bytes; rt->object_count++;
    return obj;
}

LumaValue luma_string_n(LumaRuntime *rt, const char *text, size_t length) {
    if (!text && length) { luma_runtime_set_error(rt, "string source is null"); return luma_nil(); }
    if (length == SIZE_MAX) { luma_runtime_set_error(rt, "string is too large"); return luma_nil(); }
    LumaObject *obj=allocate_object(rt,OBJ_STRING,length+1);
    if (!obj) return luma_nil();
    obj->as.string.data=(char *)malloc(length+1);
    if (!obj->as.string.data) { luma_runtime_set_error(rt,"out of memory"); return luma_nil(); }
    if (text && length) memcpy(obj->as.string.data,text,length);
    obj->as.string.data[length]='\0'; obj->as.string.length=length;
    return (LumaValue){.type=LUMA_STRING,.as.object=obj};
}
LumaValue luma_string(LumaRuntime *rt, const char *text) {
    return luma_string_n(rt,text ? text : "",text ? strlen(text) : 0);
}
const char *luma_string_data(LumaValue value) {
    if (value.type != LUMA_STRING || !value.as.object ||
        value.as.object->kind != OBJ_STRING) return NULL;
    return value.as.object->as.string.data;
}
size_t luma_string_byte_length(LumaValue value) {
    if (value.type != LUMA_STRING || !value.as.object ||
        value.as.object->kind != OBJ_STRING) return 0;
    return value.as.object->as.string.length;
}
size_t luma_string_length(LumaValue value) {
    if (value.type != LUMA_STRING || !value.as.object || value.as.object->kind != OBJ_STRING) return 0;
    const unsigned char *data=(const unsigned char *)value.as.object->as.string.data;
    size_t bytes=value.as.object->as.string.length, count=0;
    for (size_t i=0;i<bytes;i++) if ((data[i]&0xC0u)!=0x80u) count++;
    return count;
}
LumaValue luma_string_concat(LumaRuntime *rt,LumaValue left,LumaValue right) {
    if (left.type!=LUMA_STRING || right.type!=LUMA_STRING || !left.as.object || !right.as.object ||
        left.as.object->kind!=OBJ_STRING || right.as.object->kind!=OBJ_STRING) {
        luma_runtime_set_error(rt,"string concatenation requires two strings"); return luma_nil();
    }
    size_t n=left.as.object->as.string.length, m=right.as.object->as.string.length;
    if (m>=SIZE_MAX-n) { luma_runtime_set_error(rt,"string concatenation is too large"); return luma_nil(); }
    size_t roots=luma_root_count(rt);
    if (!luma_root_push(rt,&left) || !luma_root_push(rt,&right)) {
        luma_root_pop(rt,luma_root_count(rt)-roots); return luma_nil();
    }
    char *buffer=(char *)malloc(n+m+1);
    if (!buffer) {
        luma_runtime_set_error(rt,"out of memory concatenating strings");
        luma_root_pop(rt,luma_root_count(rt)-roots);
        return luma_nil();
    }
    memcpy(buffer,left.as.object->as.string.data,n);
    memcpy(buffer+n,right.as.object->as.string.data,m);
    buffer[n+m]='\0';
    LumaValue result=luma_string_n(rt,buffer,n+m);
    free(buffer);
    luma_root_pop(rt,luma_root_count(rt)-roots); return result;
}
bool luma_string_index(LumaRuntime *rt,LumaValue value,double raw,LumaValue *out) {
    if (!out || value.type!=LUMA_STRING || !value.as.object || value.as.object->kind!=OBJ_STRING) {
        luma_runtime_set_error(rt,"string indexing requires a string"); return false;
    }
    if (!isfinite(raw) || floor(raw)!=raw) { luma_runtime_set_error(rt,"string indexes must be integers"); return false; }
    size_t count=luma_string_length(value);
    if (raw<0) raw+=(double)count;
    if (raw<0 || raw>=(double)count) { luma_runtime_set_error(rt,"string index out of bounds"); return false; }
    size_t wanted=(size_t)raw, start=0, end=0, seen=0;
    const unsigned char *data=(const unsigned char *)value.as.object->as.string.data;
    size_t bytes=value.as.object->as.string.length;
    for (size_t i=0;i<bytes;i++) if ((data[i]&0xC0u)!=0x80u) {
        if (seen==wanted) start=i;
        else if (seen==wanted+1) { end=i; break; }
        seen++;
    }
    if (seen==wanted+1 && end==0) end=bytes;
    if (end<start) { luma_runtime_set_error(rt,"invalid UTF-8 string index"); return false; }
    size_t roots=luma_root_count(rt);
    if (!luma_root_push(rt,&value)) return false;
    *out=luma_string_n(rt,(const char *)data+start,end-start);
    luma_root_pop(rt,luma_root_count(rt)-roots);
    return out->type==LUMA_STRING;
}
int luma_string_compare(LumaValue left, LumaValue right) {
    if (left.type != LUMA_STRING || right.type != LUMA_STRING ||
        !left.as.object || !right.as.object ||
        left.as.object->kind != OBJ_STRING || right.as.object->kind != OBJ_STRING)
        return 0;
    size_t common = left.as.object->as.string.length < right.as.object->as.string.length
        ? left.as.object->as.string.length : right.as.object->as.string.length;
    int result = memcmp(left.as.object->as.string.data,
                        right.as.object->as.string.data, common);
    if (result) return result < 0 ? -1 : 1;
    if (left.as.object->as.string.length == right.as.object->as.string.length) return 0;
    return left.as.object->as.string.length < right.as.object->as.string.length ? -1 : 1;
}
LumaValue luma_list(LumaRuntime *rt) {
    LumaObject *obj=allocate_object(rt,OBJ_LIST,0);
    return obj ? (LumaValue){.type=LUMA_LIST,.as.object=obj} : luma_nil();
}
LumaValue luma_object(LumaRuntime *rt) {
    LumaObject *obj=allocate_object(rt,OBJ_MAP,0);
    return obj ? (LumaValue){.type=LUMA_OBJECT,.as.object=obj} : luma_nil();
}

LumaValue luma_function_new(LumaRuntime *rt,size_t entry,size_t arity,LumaValue closure) {
    if (!rt || closure.type!=LUMA_OBJECT || !closure.as.object || closure.as.object->kind!=OBJ_MAP) {
        luma_runtime_set_error(rt,"function closure must be a lexical environment object");
        return luma_nil();
    }
    size_t roots=luma_root_count(rt);
    if (!luma_root_push(rt,&closure)) return luma_nil();
    LumaObject *obj=allocate_object(rt,OBJ_FUNCTION,0);
    if (!obj) { luma_root_pop(rt,luma_root_count(rt)-roots); return luma_nil(); }
    obj->as.function.entry=entry; obj->as.function.arity=arity; obj->as.function.closure=closure;
    luma_root_pop(rt,luma_root_count(rt)-roots);
    return (LumaValue){.type=LUMA_FUNCTION,.as.object=obj};
}
bool luma_function_info(LumaValue value,size_t *entry,size_t *arity,LumaValue *closure) {
    if (value.type!=LUMA_FUNCTION || !value.as.object || value.as.object->kind!=OBJ_FUNCTION) return false;
    if (entry) *entry=value.as.object->as.function.entry;
    if (arity) *arity=value.as.object->as.function.arity;
    if (closure) *closure=value.as.object->as.function.closure;
    return true;
}

static bool valid_object(LumaRuntime *rt, LumaValue value, ObjectKind kind) {
    if (!value.as.object || value.as.object->kind!=kind) {
        luma_runtime_set_error(rt,"invalid value: expected a collection of the requested type");
        return false;
    }
    return true;
}
bool luma_list_push(LumaRuntime *rt,LumaValue list,LumaValue value) {
    if (list.type!=LUMA_LIST || !valid_object(rt,list,OBJ_LIST)) return false;
    LumaObject *o=list.as.object;
    size_t old_capacity=o->as.list.capacity;
    if (o->as.list.length == SIZE_MAX) {
        luma_runtime_set_error(rt,"list is too large");
        return false;
    }
    size_t needed=o->as.list.length+1;
    size_t next_capacity=old_capacity ? old_capacity : 8;
    while (next_capacity<needed) {
        if (next_capacity>SIZE_MAX/2) {
            luma_runtime_set_error(rt,"list capacity overflow");
            return false;
        }
        next_capacity*=2;
    }
    if (next_capacity>SIZE_MAX/sizeof(LumaValue)) {
        luma_runtime_set_error(rt,"list capacity overflow");
        return false;
    }
    size_t delta=(next_capacity-old_capacity)*sizeof(LumaValue);
    if (delta>SIZE_MAX-o->bytes || delta>SIZE_MAX-rt->heap_bytes) {
        luma_runtime_set_error(rt,"list allocation size overflow");
        return false;
    }
    if (!reserve((void **)&o->as.list.items,&o->as.list.capacity,needed,sizeof(LumaValue))) {
        luma_runtime_set_error(rt,"out of memory growing list"); return false;
    }
    o->bytes+=delta;
    rt->heap_bytes+=delta;
    o->as.list.items[o->as.list.length++]=value; return true;
}
LumaValue luma_list_concat(LumaRuntime *rt,LumaValue left,LumaValue right) {
    if (left.type!=LUMA_LIST || right.type!=LUMA_LIST || !left.as.object || !right.as.object ||
        left.as.object->kind!=OBJ_LIST || right.as.object->kind!=OBJ_LIST) {
        luma_runtime_set_error(rt,"list concatenation requires two lists"); return luma_nil();
    }
    size_t roots=luma_root_count(rt); LumaValue result=luma_nil();
    if (!luma_root_push(rt,&left) || !luma_root_push(rt,&right) || !luma_root_push(rt,&result)) {
        luma_root_pop(rt,luma_root_count(rt)-roots); return luma_nil();
    }
    result=luma_list(rt); bool ok=result.type==LUMA_LIST;
    size_t n=luma_list_length(left), m=luma_list_length(right);
    for(size_t i=0;ok && i<n;i++){LumaValue item;ok=luma_list_get(rt,left,i,&item)&&luma_list_push(rt,result,item);}
    for(size_t i=0;ok && i<m;i++){LumaValue item;ok=luma_list_get(rt,right,i,&item)&&luma_list_push(rt,result,item);}
    luma_root_pop(rt,luma_root_count(rt)-roots); return ok?result:luma_nil();
}
bool luma_list_get(LumaRuntime *rt,LumaValue list,size_t index,LumaValue *out) {
    if (!out || list.type!=LUMA_LIST || !valid_object(rt,list,OBJ_LIST)) return false;
    if (index>=list.as.object->as.list.length) { luma_runtime_set_error(rt,"list index out of bounds"); return false; }
    *out=list.as.object->as.list.items[index]; return true;
}
bool luma_list_set(LumaRuntime *rt,LumaValue list,size_t index,LumaValue value) {
    if (list.type!=LUMA_LIST || !valid_object(rt,list,OBJ_LIST)) return false;
    if (index>=list.as.object->as.list.length) { luma_runtime_set_error(rt,"list index out of bounds"); return false; }
    list.as.object->as.list.items[index]=value; return true;
}
size_t luma_list_length(LumaValue list) {
    return list.type==LUMA_LIST && list.as.object ? list.as.object->as.list.length : 0;
}

static size_t hash_key(const char *s) {
    size_t h=(size_t)1469598103934665603ull;
    for (;*s;s++) { h^=(unsigned char)*s; h*=(size_t)1099511628211ull; }
    return h;
}
static bool map_resize(LumaRuntime *rt,LumaObject *o,size_t capacity) {
    size_t old_capacity=o->as.map.capacity;
    if (!capacity || capacity<old_capacity || (capacity&(capacity-1))!=0 ||
        capacity>SIZE_MAX/sizeof(MapEntry)) {
        luma_runtime_set_error(rt,"object capacity overflow");
        return false;
    }
    size_t delta=(capacity-old_capacity)*sizeof(MapEntry);
    if (delta>SIZE_MAX-o->bytes || delta>SIZE_MAX-rt->heap_bytes) {
        luma_runtime_set_error(rt,"object allocation size overflow");
        return false;
    }
    MapEntry *entries=(MapEntry *)calloc(capacity,sizeof(MapEntry));
    if (!entries) { luma_runtime_set_error(rt,"out of memory growing object"); return false; }
    for (size_t i=0;i<o->as.map.capacity;i++) {
        MapEntry old=o->as.map.entries[i]; if (!old.occupied) continue;
        size_t slot=hash_key(old.key)&(capacity-1);
        while (entries[slot].occupied) slot=(slot+1)&(capacity-1);
        entries[slot]=old;
    }
    free(o->as.map.entries); o->as.map.entries=entries; o->as.map.capacity=capacity;
    o->bytes+=delta; rt->heap_bytes+=delta; return true;
}
bool luma_object_set(LumaRuntime *rt,LumaValue object,const char *key,LumaValue value) {
    if (object.type!=LUMA_OBJECT || !key || !valid_object(rt,object,OBJ_MAP)) return false;
    LumaObject *o=object.as.object;
    if (o->frozen) { luma_runtime_set_error(rt,"object is read-only"); return false; }
    if (o->as.map.length == SIZE_MAX) {
        luma_runtime_set_error(rt,"object has too many properties");
        return false;
    }
    size_t needed=o->as.map.length+1;
    size_t capacity=o->as.map.capacity;
    size_t threshold=capacity ? (capacity/10)*7+(((capacity%10)*7+9)/10) : 0;
    if (!capacity || needed>=threshold) {
        if (capacity>SIZE_MAX/2) {
            luma_runtime_set_error(rt,"object capacity overflow");
            return false;
        }
        size_t cap=capacity ? capacity*2 : 8;
        if (!map_resize(rt,o,cap)) return false;
    }
    size_t slot=hash_key(key)&(o->as.map.capacity-1);
    while (o->as.map.entries[slot].occupied) {
        if (strcmp(o->as.map.entries[slot].key,key)==0) { o->as.map.entries[slot].value=value; return true; }
        slot=(slot+1)&(o->as.map.capacity-1);
    }
    size_t key_length=strlen(key);
    if (key_length==SIZE_MAX) { luma_runtime_set_error(rt,"object key is too large"); return false; }
    size_t n=key_length+1;
    if (n>SIZE_MAX-o->bytes || n>SIZE_MAX-rt->heap_bytes) {
        luma_runtime_set_error(rt,"object key allocation size overflow");
        return false;
    }
    char *copy=(char *)malloc(n);
    if (!copy) { luma_runtime_set_error(rt,"out of memory copying object key"); return false; }
    memcpy(copy,key,n); o->as.map.entries[slot]=(MapEntry){copy,value,true}; o->as.map.length++;
    o->bytes+=n; rt->heap_bytes+=n; return true;
}
bool luma_object_get(LumaRuntime *rt,LumaValue object,const char *key,LumaValue *out) {
    if (!out || object.type!=LUMA_OBJECT || !key || !valid_object(rt,object,OBJ_MAP)) return false;
    LumaObject *o=object.as.object;
    if (!o->as.map.capacity) { luma_runtime_set_error(rt,"object property not found"); return false; }
    size_t slot=hash_key(key)&(o->as.map.capacity-1),start=slot;
    while (o->as.map.entries[slot].occupied) {
        if (strcmp(o->as.map.entries[slot].key,key)==0) { *out=o->as.map.entries[slot].value; return true; }
        slot=(slot+1)&(o->as.map.capacity-1); if (slot==start) break;
    }
    luma_runtime_set_error(rt,"object property not found"); return false;
}
size_t luma_object_length(LumaValue object) {
    return object.type==LUMA_OBJECT && object.as.object ? object.as.object->as.map.length : 0;
}
bool luma_object_freeze(LumaRuntime *rt,LumaValue object) {
    if (object.type!=LUMA_OBJECT || !valid_object(rt,object,OBJ_MAP)) return false;
    object.as.object->frozen=true;
    return true;
}

bool luma_root_push(LumaRuntime *rt,LumaValue *slot) {
    if (!rt || !slot) return false;
    if (rt->root_count==SIZE_MAX) {
        luma_runtime_set_error(rt,"root stack capacity overflow");
        return false;
    }
    if (!reserve((void **)&rt->roots,&rt->root_capacity,rt->root_count+1,sizeof(LumaValue *))) {
        luma_runtime_set_error(rt,"out of memory growing root stack");
        return false;
    }
    rt->roots[rt->root_count++]=slot; return true;
}
void luma_root_pop(LumaRuntime *rt,size_t count) {
    if (!rt) return;
    if (count>rt->root_count) { luma_runtime_set_error(rt,"root stack underflow"); return; }
    rt->root_count-=count;
}
size_t luma_root_count(const LumaRuntime *rt) { return rt ? rt->root_count : 0; }

static void mark_value(LumaValue);
static void mark_object(LumaObject *o) {
    if (!o || o->marked) return;
    o->marked=true;
    if (o->kind==OBJ_LIST) for(size_t i=0;i<o->as.list.length;i++) mark_value(o->as.list.items[i]);
    if (o->kind==OBJ_MAP) for(size_t i=0;i<o->as.map.capacity;i++)
        if(o->as.map.entries[i].occupied) mark_value(o->as.map.entries[i].value);
    if (o->kind==OBJ_FUNCTION) mark_value(o->as.function.closure);
}
static void mark_value(LumaValue v) {
    if (v.type==LUMA_STRING || v.type==LUMA_LIST || v.type==LUMA_OBJECT || v.type==LUMA_FUNCTION) mark_object(v.as.object);
}
void luma_runtime_collect(LumaRuntime *rt) {
    if (!rt) return;
    for(size_t i=0;i<rt->root_count;i++) if(rt->roots[i]) mark_value(*rt->roots[i]);
    LumaObject **cursor=&rt->objects;
    while(*cursor) {
        LumaObject *o=*cursor;
        if(o->marked) { o->marked=false; cursor=&o->next; continue; }
        *cursor=o->next;
        if(o->kind==OBJ_STRING) free(o->as.string.data);
        if(o->kind==OBJ_LIST) free(o->as.list.items);
        if(o->kind==OBJ_MAP) {
            for(size_t i=0;i<o->as.map.capacity;i++) if(o->as.map.entries[i].occupied) free(o->as.map.entries[i].key);
            free(o->as.map.entries);
        }
        rt->heap_bytes-=o->bytes; rt->object_count--; free(o);
    }
    rt->next_collection=rt->heap_bytes<32768 ? 65536 :
        (rt->heap_bytes>SIZE_MAX/2 ? SIZE_MAX : rt->heap_bytes*2);
}
size_t luma_runtime_heap_bytes(const LumaRuntime *rt) { return rt ? rt->heap_bytes : 0; }
size_t luma_runtime_object_count(const LumaRuntime *rt) { return rt ? rt->object_count : 0; }
const char *luma_runtime_error(const LumaRuntime *rt) { return rt && rt->error[0] ? rt->error : NULL; }
void luma_runtime_clear_error(LumaRuntime *rt) { if (rt) rt->error[0] = '\0'; }
void luma_runtime_set_error(LumaRuntime *rt,const char *message) {
    if(!rt) return;
    snprintf(rt->error,sizeof(rt->error),"%s",message ? message : "runtime error");
}
bool luma_runtime_has_capability(const LumaRuntime *rt,const char *capability) {
    if (!rt || !capability) return false;
    for (size_t i=0;i<rt->capability_count;i++)
        if (strcmp(rt->capabilities[i],capability)==0) return true;
    return false;
}

bool luma_runtime_grant_capability(LumaRuntime *rt,const char *capability) {
    if (!rt || !valid_capability(capability)) {
        luma_runtime_set_error(rt,"invalid capability identifier");
        return false;
    }
    if (luma_runtime_has_capability(rt,capability)) return true;
    if (rt->capability_count==SIZE_MAX ||
        !reserve((void **)&rt->capabilities,&rt->capability_capacity,
                 rt->capability_count+1,sizeof(char *))) {
        luma_runtime_set_error(rt,"out of memory granting capability");
        return false;
    }
    char *copy=copy_text(capability);
    if (!copy) { luma_runtime_set_error(rt,"out of memory copying capability"); return false; }
    rt->capabilities[rt->capability_count++]=copy;
    return true;
}

bool luma_runtime_revoke_capability(LumaRuntime *rt,const char *capability) {
    if (!rt || !capability) return false;
    for (size_t i=0;i<rt->capability_count;i++) {
        if (strcmp(rt->capabilities[i],capability)==0) {
            free(rt->capabilities[i]);
            rt->capabilities[i]=rt->capabilities[--rt->capability_count];
            return true;
        }
    }
    return false;
}

LumaValue luma_runtime_plugins(LumaRuntime *rt) {
    return rt ? rt->plugins : luma_nil();
}

bool luma_plugin_register_function(LumaRuntime *rt,const char *plugin_id,const char *name,
                                   LumaNativeFn callback,size_t minimum,size_t maximum,
                                   const char *capability) {
    if (!rt || rt->plugins_sealed) {
        luma_runtime_set_error(rt,"plugin registry is sealed");
        return false;
    }
    if (!valid_identifier(plugin_id,true) || !valid_identifier(name,false) ||
        !callback || maximum<minimum) {
        luma_runtime_set_error(rt,"invalid plugin function registration");
        return false;
    }
    if (capability && (!valid_capability(capability) ||
                       !luma_runtime_has_capability(rt,capability))) {
        luma_runtime_set_error(rt,"plugin capability has not been granted");
        return false;
    }

    LumaValue namespace_value=luma_nil();
    bool namespace_exists=false;
    LumaObject *root=rt->plugins.as.object;
    if (root->as.map.capacity) {
        size_t slot=hash_key(plugin_id)&(root->as.map.capacity-1),start=slot;
        while (root->as.map.entries[slot].occupied) {
            if (strcmp(root->as.map.entries[slot].key,plugin_id)==0) {
                namespace_value=root->as.map.entries[slot].value;
                namespace_exists=true;
                break;
            }
            slot=(slot+1)&(root->as.map.capacity-1);
            if (slot==start) break;
        }
    }
    if (!namespace_exists) {
        namespace_value=luma_object(rt);
        if (namespace_value.type!=LUMA_OBJECT) return false;
        if (!luma_object_set(rt,rt->plugins,plugin_id,namespace_value)) return false;
    }
    if (namespace_value.type!=LUMA_OBJECT || !valid_object(rt,namespace_value,OBJ_MAP)) {
        luma_runtime_set_error(rt,"plugin namespace is invalid");
        return false;
    }
    LumaObject *space=namespace_value.as.object;
    if (space->frozen) { luma_runtime_set_error(rt,"plugin namespace is sealed"); return false; }
    if (space->as.map.capacity) {
        size_t slot=hash_key(name)&(space->as.map.capacity-1),start=slot;
        while (space->as.map.entries[slot].occupied) {
            if (strcmp(space->as.map.entries[slot].key,name)==0) {
                luma_runtime_set_error(rt,"plugin function is already registered");
                return false;
            }
            slot=(slot+1)&(space->as.map.capacity-1);
            if (slot==start) break;
        }
    }

    LumaPluginFunction *binding=(LumaPluginFunction *)calloc(1,sizeof(*binding));
    if (!binding) { luma_runtime_set_error(rt,"out of memory registering plugin function"); return false; }
    binding->plugin_id=copy_text(plugin_id);
    binding->name=copy_text(name);
    binding->capability=capability ? copy_text(capability) : NULL;
    binding->callback=callback;
    binding->minimum=minimum;
    binding->maximum=maximum;
    binding->has_maximum=(maximum!=LUMA_PLUGIN_ARITY_UNBOUNDED);
    if (!binding->plugin_id || !binding->name || (capability && !binding->capability)) {
        free(binding->plugin_id); free(binding->name); free(binding->capability); free(binding);
        luma_runtime_set_error(rt,"out of memory copying plugin function metadata");
        return false;
    }
    LumaValue function={.type=LUMA_PLUGIN_FUNCTION,.as.plugin_function=binding};
    if (!luma_object_set(rt,namespace_value,name,function)) {
        free(binding->plugin_id); free(binding->name); free(binding->capability); free(binding);
        return false;
    }
    binding->next=rt->plugin_functions;
    rt->plugin_functions=binding;
    return true;
}

bool luma_runtime_seal_plugins(LumaRuntime *rt) {
    if (!rt) return false;
    if (rt->plugins_sealed) return true;
    LumaObject *root=rt->plugins.as.object;
    if (!root || root->kind!=OBJ_MAP) {
        luma_runtime_set_error(rt,"plugin registry is invalid");
        return false;
    }
    for (size_t i=0;i<root->as.map.capacity;i++) {
        MapEntry *entry=&root->as.map.entries[i];
        if (!entry->occupied) continue;
        if (entry->value.type!=LUMA_OBJECT || !valid_object(rt,entry->value,OBJ_MAP)) return false;
        entry->value.as.object->frozen=true;
    }
    root->frozen=true;
    rt->plugins_sealed=true;
    return true;
}

LumaPluginAPI luma_plugin_api(LumaRuntime *rt) {
    LumaPluginAPI api;
    memset(&api,0,sizeof(api));
    api.api_version=LUMA_PLUGIN_API_VERSION;
    api.struct_size=(uint32_t)sizeof(api);
    api.runtime=rt;
    api.register_function=luma_plugin_register_function;
    api.has_capability=luma_runtime_has_capability;
    api.set_error=luma_runtime_set_error;
    return api;
}

void luma_runtime_free(LumaRuntime *rt) {
    if(!rt) return;
    rt->root_count=0; luma_runtime_collect(rt);
    free(rt->roots);
    for (size_t i=0;i<rt->capability_count;i++) free(rt->capabilities[i]);
    free(rt->capabilities);
    LumaPluginFunction *binding=rt->plugin_functions;
    while (binding) {
        LumaPluginFunction *next=binding->next;
        free(binding->plugin_id); free(binding->name); free(binding->capability); free(binding);
        binding=next;
    }
    free(rt);
}

bool luma_truthy(LumaValue v) {
    if(v.type==LUMA_NIL) return false;
    if(v.type==LUMA_BOOL) return v.as.boolean;
    if(v.type==LUMA_NUMBER) return v.as.number != 0.0;
    if(v.type==LUMA_STRING) return v.as.object && v.as.object->as.string.length > 0;
    if(v.type==LUMA_LIST) return v.as.object && v.as.object->as.list.length > 0;
    if(v.type==LUMA_OBJECT) return v.as.object && v.as.object->as.map.length > 0;
    return true;
}
bool luma_equal(LumaValue a,LumaValue b) {
    if(a.type!=b.type) return false;
    switch(a.type) {
        case LUMA_NIL:return true;
        case LUMA_BOOL:return a.as.boolean==b.as.boolean;
        case LUMA_NUMBER:return a.as.number==b.as.number;
        case LUMA_STRING:
            return a.as.object && b.as.object &&
                a.as.object->as.string.length==b.as.object->as.string.length &&
                memcmp(a.as.object->as.string.data,b.as.object->as.string.data,a.as.object->as.string.length)==0;
        case LUMA_PLUGIN_FUNCTION:return a.as.plugin_function==b.as.plugin_function;
        case LUMA_OBJECT:case LUMA_LIST:case LUMA_FUNCTION:return a.as.object==b.as.object;
        case LUMA_NATIVE:return a.as.native==b.as.native;
    }
    return false;
}
const char *luma_type_name(LumaValue v) {
    static const char *names[]={"null","boolean","number","string","list","object","function","function","function"};
    return (unsigned)v.type<sizeof(names)/sizeof(names[0]) ? names[v.type] : "unknown";
}
LumaValue luma_to_string(LumaRuntime *rt,LumaValue v) {
    char buffer[96];
    switch(v.type) {
        case LUMA_NIL:return luma_string(rt,"nil");
        case LUMA_BOOL:return luma_string(rt,v.as.boolean?"true":"false");
        case LUMA_NUMBER:
            snprintf(buffer,sizeof(buffer),"%.15g",v.as.number); return luma_string(rt,buffer);
        case LUMA_STRING:return v;
        case LUMA_LIST:return luma_string(rt,"[list]");
        case LUMA_OBJECT:return luma_string(rt,"{object}");
        case LUMA_NATIVE:return luma_string(rt,"<function>");
        case LUMA_PLUGIN_FUNCTION:return luma_string(rt,"<plugin function>");
        case LUMA_FUNCTION:return luma_string(rt,"<function>");
    }
    return luma_string(rt,"<unknown>");
}
bool luma_call(LumaRuntime *rt,LumaValue callee,const LumaValue *args,size_t count,LumaValue *out) {
    if(!rt || !out || (count && !args)) {
        luma_runtime_set_error(rt,"invalid native function call"); return false;
    }
    LumaNativeFn callback=NULL;
    if (callee.type==LUMA_NATIVE) callback=callee.as.native;
    else if (callee.type==LUMA_PLUGIN_FUNCTION && callee.as.plugin_function) {
        LumaPluginFunction *binding=callee.as.plugin_function;
        if (count<binding->minimum || (binding->has_maximum && count>binding->maximum)) {
            luma_runtime_set_error(rt,"plugin function received an invalid number of arguments");
            return false;
        }
        if (binding->capability && !luma_runtime_has_capability(rt,binding->capability)) {
            luma_runtime_set_error(rt,"plugin capability has been revoked");
            return false;
        }
        callback=binding->callback;
    }
    if (!callback) {
        luma_runtime_set_error(rt,"value is not a callable native function");
        return false;
    }
    if (count > SIZE_MAX / sizeof(LumaValue)) {
        luma_runtime_set_error(rt,"native call has too many arguments");
        return false;
    }
    if (rt->call_depth >= 1024u) {
        luma_runtime_set_error(rt,"maximum native call depth exceeded"); return false;
    }
    LumaValue *rooted_args = count ? (LumaValue *)malloc(count * sizeof(LumaValue)) : NULL;
    if (count && !rooted_args) {
        luma_runtime_set_error(rt,"out of memory preparing native call"); return false;
    }
    if (count) memcpy(rooted_args,args,count*sizeof(LumaValue));
    size_t root_base = luma_root_count(rt);
    bool roots_ok = true;
    for (size_t i=0;i<count;i++) {
        if (!luma_root_push(rt,&rooted_args[i])) { roots_ok=false; break; }
    }
    if (!roots_ok) {
        luma_root_pop(rt,luma_root_count(rt)-root_base);
        free(rooted_args); return false;
    }
    rt->call_depth++;
    *out=callback(rt,rooted_args,count);
    rt->call_depth--;
    luma_root_pop(rt,luma_root_count(rt)-root_base);
    free(rooted_args);
    return luma_runtime_error(rt)==NULL;
}
