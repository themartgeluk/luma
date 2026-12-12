from __future__ import annotations

from . import ast_nodes as A
from .errors import TypeCheckError

ALIASES = {
    "Text": "string", "String": "string", "string": "string",
    "Number": "number", "number": "number", "Boolean": "boolean",
    "Bool": "boolean", "boolean": "boolean", "Nil": "null",
    "Null": "null", "null": "null", "List": "list", "list": "list",
    "Object": "object", "object": "object", "Function": "function",
    "Any": "Any", "any": "Any", "Void": "null",
}
BUILTINS = {
    "say": ([], "null"), "input": (["string?"], "string"),
    "length": (["Any"], "number"), "type": (["Any"], "string"),
    "number": (["Any"], "number"), "text": (["Any"], "string"),
    "random": ([], "number"), "range": (["number"], "list"), "clock": ([], "number"),
}

def normalize_type(name: str) -> str:
    name = name.strip()
    if not name: return "Any"
    if "|" in name:
        return " | ".join(sorted({normalize_type(part) for part in name.split("|")}))
    optional = name.endswith("?")
    if optional: name = name[:-1].strip()
    if "<" in name and name.endswith(">"):
        base, inner = name.split("<", 1)
        args = split_generic_args(inner[:-1])
        result = ALIASES.get(base.strip(), base.strip()) + "<" + ", ".join(normalize_type(x) for x in args) + ">"
    else:
        result = ALIASES.get(name, name)
    return result + " | null" if optional else result

def split_generic_args(value: str) -> list[str]:
    parts=[]; depth=0; start=0
    for i,ch in enumerate(value):
        if ch=="<": depth+=1
        elif ch==">": depth-=1
        elif ch=="," and depth==0: parts.append(value[start:i].strip()); start=i+1
    parts.append(value[start:].strip())
    return [p for p in parts if p]

def union_parts(value: str) -> set[str]:
    return {part.strip() for part in value.split("|")}

def compatible(actual: str, expected: str) -> bool:
    actual, expected = normalize_type(actual), normalize_type(expected)
    if actual == "Any" or expected == "Any" or actual == expected: return True
    if " | " in expected:
        return all(any(compatible(a, e) for e in union_parts(expected)) for a in union_parts(actual))
    if " | " in actual:
        return all(compatible(a, expected) for a in union_parts(actual))
    if "<" in actual and "<" in expected and actual.split("<",1)[0] == expected.split("<",1)[0]:
        actual_args=split_generic_args(actual[actual.index("<")+1:-1])
        expected_args=split_generic_args(expected[expected.index("<")+1:-1])
        if len(actual_args)==len(expected_args):
            return all(e=="Any" or a=="Any" or compatible(a,e) for a,e in zip(actual_args,expected_args))
    return False

class TypeChecker:
    """Conservative static checker: it enforces declared contracts and infers simple expressions."""
    def __init__(self, filename: str = "<source>", source: str = ""):
        self.filename=filename; self.source=source
        self.scopes=[{}]; self.functions={}; self.return_types=[]; self.structs={}; self.enums={}; self.aliases={}; self.alias_nodes={}; self.struct_methods={}; self.interfaces={}; self.interface_nodes={}; self.struct_interfaces={}; self.struct_nodes={}

    def fail(self, message: str, node):
        raise TypeCheckError(message, filename=self.filename, line=getattr(node,"line",1),
                             column=getattr(node,"column",1), source=self.source)

    def lookup(self, name: str) -> str:
        for scope in reversed(self.scopes):
            if name in scope: return scope[name]
        return "Any"

    def define(self, name: str, value: str, node):
        if name in self.scopes[-1]: self.fail(f"'{name}' is already defined in this scope", node)
        self.scopes[-1][name]=value

    def resolve_type(self, name, seen=None):
        value=normalize_type(name)
        seen=set() if seen is None else seen
        if value in self.aliases:
            if value in seen:
                raise ValueError(f"Recursive type alias involving '{value}'")
            return self.resolve_type(self.aliases[value],seen|{value})
        if " | " in value:
            return " | ".join(sorted({self.resolve_type(part,seen) for part in value.split(" | ")}))
        if value.endswith("?"):
            return self.resolve_type(value[:-1],seen)+" | null"
        if "<" in value and value.endswith(">"):
            base,inner=value.split("<",1)
            args=split_generic_args(inner[:-1])
            return base+"<"+", ".join(self.resolve_type(arg,seen) for arg in args)+">"
        if value in self.structs:return "struct:"+value
        if value in self.enums:return "enum:"+value
        return value

    @staticmethod
    def _unify(expected, actual, parameters, inferred):
        expected=normalize_type(expected)
        actual=normalize_type(actual)
        if expected in parameters:
            previous=inferred.get(expected)
            if previous is None: inferred[expected]=actual; return True
            return compatible(actual,previous) and compatible(previous,actual)
        if "<" in expected and "<" in actual:
            eb,ei=expected.split("<",1); ab,ai=actual.split("<",1)
            ea=split_generic_args(ei[:-1]); aa=split_generic_args(ai[:-1])
            if eb!=ab or len(ea)!=len(aa): return False
            return all(TypeChecker._unify(e,a,parameters,inferred) for e,a in zip(ea,aa))
        if " | " in expected:
            return any(TypeChecker._unify(part,actual,parameters,inferred) for part in expected.split(" | "))
        return compatible(actual,expected)

    @staticmethod
    def _substitute(value, inferred):
        value=normalize_type(value)
        if value in inferred:return inferred[value]
        if " | " in value:
            return " | ".join(sorted({TypeChecker._substitute(p,inferred) for p in value.split(" | ")}))
        if "<" in value and value.endswith(">"):
            base,inner=value.split("<",1)
            return base+"<"+", ".join(TypeChecker._substitute(p,inferred) for p in split_generic_args(inner[:-1]))+">"
        return value

    def check(self, program: A.Program):
        # The interpreter stores top-level values and declarations in one global
        # environment. Detect collisions here instead of deferring them to runtime.
        declarations={}
        for original in program.statements:
            node=original.statement if isinstance(original,A.Export) else original
            if isinstance(node,(A.Function,A.Struct,A.Enum,A.Let,A.Constant)):
                previous=declarations.get(node.name)
                if previous is not None:
                    self.fail(f"'{node.name}' is declared more than once at top level",node)
                declarations[node.name]=node
        for node in program.statements:
            if isinstance(node,A.Export):
                node=node.statement
            if isinstance(node,A.Interface):
                if node.name in self.interfaces or node.name in self.aliases or node.name in self.structs or node.name in self.enums:
                    self.fail(f"Type '{node.name}' is already declared",node)
                self.interfaces[node.name]={name:(params,return_type) for name,params,return_type in node.methods}
                self.interface_nodes[node.name]=node
                self.scopes[0][node.name]="interface"
            elif isinstance(node,A.TypeAlias):
                if node.name in self.aliases or node.name in self.structs or node.name in self.enums or node.name in self.interfaces:
                    self.fail(f"Type '{node.name}' is already declared",node)
                self.aliases[node.name]=node.target
                self.alias_nodes[node.name]=node
                self.scopes[0][node.name]="type-alias"
            elif isinstance(node,A.Struct):
                if node.name in self.structs or node.name in self.enums or node.name in self.aliases or node.name in self.interfaces:self.fail(f"Type '{node.name}' is already declared",node)
                fields={}
                for field_name,field_type in node.fields:
                    if field_name in fields:self.fail(f"Duplicate field '{field_name}' in struct '{node.name}'",node)
                    fields[field_name]=field_type
                methods={}
                for method in node.methods:
                    if method.name in fields or method.name in methods:self.fail(f"Duplicate struct member '{method.name}'",method)
                    methods[method.name]=method
                self.structs[node.name]=fields
                self.struct_methods[node.name]=methods
                self.struct_interfaces[node.name]=node.interfaces
                self.struct_nodes[node.name]=node
                self.scopes[0][node.name]="struct:"+node.name
            elif isinstance(node,A.Enum):
                if node.name in self.structs or node.name in self.enums or node.name in self.aliases or node.name in self.interfaces:self.fail(f"Type '{node.name}' is already declared",node)
                self.enums[node.name]=set(node.variants)
                self.scopes[0][node.name]="enum-type:"+node.name
            elif isinstance(node, A.Function):
                self.functions[node.name] = (node.param_types, node.return_type, node.params, node.generic_params)
                self.scopes[0][node.name] = "function"
        for alias_name,alias_node in self.alias_nodes.items():
            try:self.resolve_type(alias_name)
            except ValueError as exc:self.fail(str(exc),alias_node)
        for struct_name,interface_names in self.struct_interfaces.items():
            struct_node=self.struct_nodes[struct_name]
            for interface_name in interface_names:
                if interface_name not in self.interfaces:
                    self.fail(f"Struct '{struct_name}' implements unknown interface '{interface_name}'",struct_node)
                for method_name,(required_params,required_return) in self.interfaces[interface_name].items():
                    implementation=self.struct_methods[struct_name].get(method_name)
                    if implementation is None:
                        self.fail(f"Struct '{struct_name}' does not implement '{interface_name}.{method_name}'",struct_node)
                    actual_params=implementation.params
                    actual_types=implementation.param_types or [None]*len(actual_params)
                    if len(actual_params)!=len(required_params):
                        self.fail(f"Method '{method_name}' does not match interface '{interface_name}' parameter count",implementation)
                    for index,((actual_name,_),(required_name,required_type)) in enumerate(zip(actual_params,required_params)):
                        actual_type=actual_types[index] if index<len(actual_types) else None
                        if actual_name!=required_name or normalize_type(actual_type or "Any")!=normalize_type(required_type or "Any"):
                            self.fail(f"Method '{method_name}' does not match parameter {index+1} required by interface '{interface_name}'",implementation)
                    if normalize_type(implementation.return_type or "Any")!=normalize_type(required_return or "Any"):
                        self.fail(f"Method '{method_name}' does not match return type required by interface '{interface_name}'",implementation)
        self.block(program.statements, new_scope=False)
        return program

    def block(self, statements, new_scope=True):
        if new_scope: self.scopes.append({})
        try:
            for node in statements: self.statement(node)
        finally:
            if new_scope: self.scopes.pop()

    def statement(self, node):
        if isinstance(node,A.Export): return self.statement(node.statement)
        if isinstance(node,(A.Let,A.Constant)):
            actual=self.expression(node.value)
            expected=self.resolve_type(node.annotation) if node.annotation else actual
            if node.annotation and not compatible(actual,expected):
                self.fail(f"Cannot assign {actual} to '{node.name}' declared as {expected}",node)
            self.define(node.name,expected,node); return
        if isinstance(node,A.Assign):
            actual=self.expression(node.value)
            if isinstance(node.target,A.Variable):
                expected=self.lookup(node.target.name)
                if expected!="Any" and not compatible(actual,expected):
                    self.fail(f"Cannot assign {actual} to '{node.target.name}' of type {expected}",node)
            elif isinstance(node.target,A.Get):
                expected=self.expression(node.target)
                if expected!="Any" and not compatible(actual,expected):
                    self.fail(f"Cannot assign {actual} to field '{node.target.name}' of type {expected}",node)
            else: self.expression(node.target)
            return
        if isinstance(node,A.TryCatch):
            self.block(node.body)
            self.scopes.append({})
            self.define(node.error_name,"object",node)
            self.block(node.catcher,new_scope=False)
            self.scopes.pop()
            self.block(node.finalizer)
            return
        if isinstance(node,A.Throw):
            self.expression(node.value)
            return
        if isinstance(node,A.Struct):
            for method in node.methods:self.function(method,"struct:"+node.name)
            return
        if isinstance(node,(A.Enum,A.TypeAlias,A.Interface)): return
        if isinstance(node,A.Match):
            value_type=self.expression(node.value)
            seen=set()
            wildcard=False
            for case in node.cases:
                is_wildcard=isinstance(case.pattern,A.Variable) and case.pattern.name=="_"
                if is_wildcard:
                    if wildcard:self.fail("Duplicate wildcard match case",case)
                    wildcard=True
                else:
                    pattern_type=self.expression(case.pattern)
                    if not compatible(pattern_type,value_type) and not compatible(value_type,pattern_type):
                        self.fail(f"Match pattern has type {pattern_type}, but value has type {value_type}",case)
                    if isinstance(case.pattern,A.Get) and isinstance(case.pattern.obj,A.Variable):
                        enum_name=case.pattern.obj.name
                        if enum_name in self.enums:
                            if case.pattern.name in seen:self.fail(f"Duplicate match case '{enum_name}.{case.pattern.name}'",case)
                            seen.add(case.pattern.name)
                self.block(case.body)
            self.block(node.otherwise)
            if value_type.startswith("enum:") and not wildcard and not node.otherwise:
                enum_name=value_type.split(":",1)[1]
                missing=self.enums[enum_name]-seen
                if missing:self.fail(f"Non-exhaustive match for {enum_name}; missing: {', '.join(sorted(missing))}",node)
            return
        if isinstance(node,A.Function):
            self.function(node); return
        if isinstance(node,A.Say): self.expression(node.value); return
        if isinstance(node,A.ExprStmt): self.expression(node.expression); return
        if isinstance(node,A.Return):
            actual="null" if node.value is None else self.expression(node.value)
            if self.return_types:
                expected=self.return_types[-1]
                if expected and not compatible(actual,self.resolve_type(expected)):
                    self.fail(f"Function returns {actual}, but declares {self.resolve_type(expected)}",node)
            return
        if isinstance(node,A.If):
            for condition,body in node.branches:
                self.expression(condition); self.block(body)
            self.block(node.otherwise); return
        if isinstance(node,A.While):
            self.expression(node.condition); self.block(node.body); return
        if isinstance(node,A.Repeat):
            count=self.expression(node.count)
            if count not in ("number","Any"): self.fail("repeat count must be a Number",node)
            self.block(node.body); return
        if isinstance(node,(A.Break,A.Continue,A.Import,A.FromImport)): return

    def function(self,node,receiver_type=None):
        param_types=node.param_types or [None]*len(node.params)
        self.scopes.append({})
        if receiver_type:self.define("self",receiver_type,node)
        for index,(name,default) in enumerate(node.params):
            declared=param_types[index] if index<len(param_types) else None
            inferred=self.resolve_type(declared) if declared else ("Any" if default is None else self.expression(default))
            if default is not None and declared and not compatible(self.expression(default),inferred):
                self.fail(f"Default value for '{name}' does not match {inferred}",node)
            self.define(name,inferred,node)
        self.return_types.append(node.return_type)
        try: self.block(node.body,new_scope=False)
        finally:
            self.return_types.pop(); self.scopes.pop()

    def expression(self,node) -> str:
        if node is None: return "null"
        if isinstance(node,A.Literal):
            if node.value is None:return "null"
            if isinstance(node.value,bool):return "boolean"
            if isinstance(node.value,(int,float)):return "number"
            if isinstance(node.value,str):return "string"
        if isinstance(node,(A.Interpolated,)): return "string"
        if isinstance(node,A.Variable):
            if node.name in self.structs:return "struct:"+node.name
            if node.name in self.enums:return "enum-type:"+node.name
            return self.lookup(node.name)
        if isinstance(node,A.ListLiteral):
            items=[self.expression(x) for x in node.items]
            element=items[0] if items and all(x==items[0] for x in items) else "Any"
            return f"list<{element}>"
        if isinstance(node,A.ObjectLiteral):
            for _,value in node.entries:self.expression(value)
            return "object"
        if isinstance(node,A.Unary):
            right=self.expression(node.right)
            if node.op=="MINUS" and right not in ("number","Any"):self.fail("Unary '-' requires a Number",node)
            return "boolean" if node.op=="NOT" else "number"
        if isinstance(node,A.Binary):
            left=self.expression(node.left);right=self.expression(node.right)
            if node.op in ("PLUS","MINUS","STAR","SLASH","PERCENT","POWER"):
                if node.op=="PLUS" and left==right and (left=="string" or left=="list" or left.startswith("list<")):
                    return left
                if left not in ("number","Any") or right not in ("number","Any"):
                    self.fail(f"Operator {node.op.lower()} requires compatible operands, got {left} and {right}",node)
                return "number"
            if node.op in ("LT","LE","GT","GE"):
                if left!="Any" and right!="Any" and not (left==right and left in ("number","string")):
                    self.fail(f"Comparison requires two numbers or two strings, got {left} and {right}",node)
                return "boolean"
            if node.op in ("AND","OR"):return "boolean"
            return "boolean"
        if isinstance(node,A.Get):
            owner=self.expression(node.obj)
            if owner.startswith("enum-type:"):
                enum_name=owner.split(":",1)[1]
                if node.name not in self.enums[enum_name]:self.fail(f"Enum {enum_name} has no variant '{node.name}'",node)
                return "enum:"+enum_name
            if owner.startswith("struct:"):
                struct_name=owner.split(":",1)[1]
                field_type=self.structs[struct_name].get(node.name)
                if field_type is not None:return self.resolve_type(field_type)
                if node.name in self.struct_methods.get(struct_name,{}):return "function"
                self.fail(f"Struct {struct_name} has no field or method '{node.name}'",node)
            return "Any"
        if isinstance(node,A.Index):
            obj=self.expression(node.obj);index=self.expression(node.index)
            if obj.startswith("list<") and index not in ("number","Any"):self.fail("List indexes must be Numbers",node)
            if obj=="string" and index not in ("number","Any"):self.fail("String indexes must be Numbers",node)
            if obj.startswith("list<") and obj.endswith(">"):return obj[5:-1]
            return "Any"
        if isinstance(node,A.Call):
            callee=self.expression(node.callee)
            name=node.callee.name if isinstance(node.callee,A.Variable) else None
            positional=[self.expression(x) for x in node.args]
            named={}
            for key,value in node.named_args:
                if key in named:self.fail(f"Parameter '{key}' was supplied more than once",node)
                named[key]=self.expression(value)
            if isinstance(node.callee,A.Get):
                owner_type=self.expression(node.callee.obj)
                if owner_type.startswith("struct:"):
                    struct_name=owner_type.split(":",1)[1]
                    method=self.struct_methods.get(struct_name,{}).get(node.callee.name)
                    if method is not None:
                        params=method.params
                        if len(positional)+len(named)>len(params):self.fail(f"Method '{method.name}' received too many arguments",node)
                        supplied={}
                        for index,value in enumerate(positional):supplied[params[index][0]]=value
                        for key,value in named.items():
                            if key not in [param for param,_ in params]:self.fail(f"Method '{method.name}' has no parameter '{key}'",node)
                            if key in supplied:self.fail(f"Parameter '{key}' was supplied more than once",node)
                            supplied[key]=value
                        missing=[param for param,default in params if default is None and param not in supplied]
                        if missing:self.fail(f"Method '{method.name}' is missing argument '{missing[0]}'",node)
                        param_types=method.param_types or [None]*len(params)
                        for index,(param,_) in enumerate(params):
                            expected=param_types[index] if index<len(param_types) else None
                            if param in supplied and expected and not compatible(supplied[param],self.resolve_type(expected)):
                                self.fail(f"Argument '{param}' expects {self.resolve_type(expected)}, got {supplied[param]}",node)
                        return self.resolve_type(method.return_type) if method.return_type else "Any"
            if name in self.structs:
                fields=list(self.structs[name].items())
                if len(positional)+len(named)>len(fields):self.fail(f"Struct {name} received too many field values",node)
                supplied={fields[i][0]:value for i,value in enumerate(positional)}
                for key,value in named.items():
                    if key not in self.structs[name]:self.fail(f"Struct {name} has no field '{key}'",node)
                    if key in supplied:self.fail(f"Field '{key}' was supplied more than once",node)
                    supplied[key]=value
                missing=[field for field,_ in fields if field not in supplied]
                if missing:self.fail(f"Struct {name} is missing field '{missing[0]}'",node)
                for field,field_type in fields:
                    expected=self.resolve_type(field_type)
                    if not compatible(supplied[field],expected):self.fail(f"Field '{field}' expects {expected}, got {supplied[field]}",node)
                return "struct:"+name
            if name in self.functions:
                param_types,return_type,params,generic_params=self.functions[name]
                has_contract=bool(return_type or generic_params or any(param_types))
                if not has_contract:
                    # Preserve dynamic arity/name errors for legacy unannotated functions.
                    seen={params[index][0] for index in range(min(len(positional),len(params)))}
                    for key in node.named_args:
                        argument_name=key[0]
                        if argument_name in seen:
                            self.fail(f"Parameter '{argument_name}' was supplied more than once",node)
                        seen.add(argument_name)
                    return "Any"
                if len(positional)+len(named)>len(params):self.fail(f"Function '{name}' received too many arguments",node)
                supplied={}
                for i,value in enumerate(positional):supplied[params[i][0]]=value
                for key,value in named.items():
                    if key not in [p[0] for p in params]:self.fail(f"Function '{name}' has no parameter '{key}'",node)
                    if key in supplied:self.fail(f"Parameter '{key}' was supplied more than once",node)
                    supplied[key]=value
                required=[p[0] for p in params if p[1] is None]
                missing=[p for p in required if p not in supplied]
                if missing:self.fail(f"Function '{name}' is missing argument '{missing[0]}'",node)
                inferred={}
                for index,(param,_) in enumerate(params):
                    expected=param_types[index] if index<len(param_types) and param_types[index] else "Any"
                    if param in supplied and not self._unify(expected,supplied[param],set(generic_params),inferred):
                        resolved=self._substitute(expected,inferred)
                        self.fail(f"Argument '{param}' expects {resolved}, got {supplied[param]}",node)
                for parameter in generic_params:
                    if parameter not in inferred:
                        self.fail(f"Cannot infer generic type '{parameter}' when calling '{name}'",node)
                return self.resolve_type(self._substitute(return_type,inferred)) if return_type else "Any"
            if name in BUILTINS:
                for value in named.values(): self.fail(f"Built-in '{name}' does not accept named arguments",node)
                return BUILTINS[name][1]
            return "Any"
        return "Any"

def check_program(program: A.Program, *, filename: str = "<source>", source: str = ""):
    return TypeChecker(filename,source).check(program)
