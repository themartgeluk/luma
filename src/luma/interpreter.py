from __future__ import annotations
import random as _random
import time
from typing import Callable
from . import ast_nodes as A
from .environment import Environment
from .runtime import LumaFunction, NativeFunction, BoundMethod, LumaStructType, LumaStructInstance, LumaEnumType, LumaEnumValue
from .errors import RuntimeLumaError

class _Return(Exception):
    def __init__(self,value): self.value=value
class _Break(Exception): pass
class _Continue(Exception): pass
class _Thrown(Exception):
    def __init__(self,value,node): self.value=value; self.node=node

class Interpreter:
    MAX_ITERATIONS=1_000_000
    def __init__(self,output:Callable[[object],None]=print,input_fn:Callable[[str],str]=input,*,source:str="",filename:str="<source>",module_loader=None,trace_hook=None,plugin_host=None):
        from pathlib import Path
        self.output=output; self.input_fn=input_fn; self.source=source; self.filename=filename
        source_dir=Path(filename).resolve().parent if filename!="<source>" else Path.cwd()
        self.project_root=next((p for p in (source_dir,*source_dir.parents) if (p/"luma.toml").is_file()),source_dir)
        self.trace_hook=trace_hook
        self.module_loader=module_loader
        if self.module_loader is None:
            from .module_system import ModuleLoader
            self.module_loader=ModuleLoader(self.project_root,output,input_fn)
        self.exports={}
        self.globals=Environment(); self.env=self.globals; self.loop_depth=0; self.function_depth=0
        self._install_builtins()
        if plugin_host is not None:
            from .plugin_api import PluginHost
            if not isinstance(plugin_host, PluginHost):
                raise TypeError("plugin_host must be a PluginHost instance")
            plugin_host.install(self)
    def _install(self,name,fn,minimum,maximum=None): self.globals.define(name,NativeFunction(name,fn,minimum,maximum),True)
    def _install_builtins(self):
        self._install("say",self._builtin_say,0,None)
        self._install("input",lambda prompt="":self.input_fn(str(prompt)),0,1)
        self._install("length",self._length,1,1)
        self._install("type",lambda x:self.type_name(x),1,1)
        self._install("number",self._number,1,1)
        self._install("text",lambda x:self.to_text(x),1,1)
        self._install("random",self._random,0,2)
        self._install("range",self._range,1,3)
        self._install("clock",lambda:time.time(),0,0)
    def _builtin_say(self,*args): self.output(" ".join(self.to_text(x) for x in args)); return None
    def _length(self,x):
        if isinstance(x,(str,list,dict)): return len(x)
        raise TypeError(f"length() does not support {self.type_name(x)}")
    def _number(self,x):
        if isinstance(x,bool): return 1 if x else 0
        try: return float(x) if isinstance(x,str) and "." in x else int(x) if isinstance(x,str) else float(x) if isinstance(x,float) else int(x)
        except (ValueError,TypeError,OverflowError): raise ValueError(f"Cannot convert {self.to_text(x)!r} to a number")
    def _random(self,a=None,b=None):
        if a is None: return _random.random()
        if b is None:
            if not isinstance(a,int) or isinstance(a,bool): raise TypeError("random(max) requires an integer")
            return _random.randint(0,a)
        if not all(isinstance(v,(int,float)) and not isinstance(v,bool) for v in (a,b)): raise TypeError("random(min, max) requires numbers")
        return _random.uniform(a,b)
    def _range(self,*args):
        if not all(isinstance(v,int) and not isinstance(v,bool) for v in args): raise TypeError("range() arguments must be integers")
        vals=range(*args)
        if len(vals)>self.MAX_ITERATIONS: raise ValueError("range() result exceeds the collection limit")
        return list(vals)
    @staticmethod
    def type_name(x):
        if x is None:return "null"
        if isinstance(x,bool):return "boolean"
        if isinstance(x,(int,float)):return "number"
        if isinstance(x,str):return "string"
        if isinstance(x,list):return "list"
        if isinstance(x,dict):return "object"
        if isinstance(x,LumaFunction):return "function"
        if isinstance(x,(NativeFunction,BoundMethod)):return "function"
        if isinstance(x,LumaStructInstance):return x.name
        if isinstance(x,LumaEnumValue):return x.enum_name
        return "unknown"
    def to_text(self,x):
        if x is None:return "nil"
        if x is True:return "true"
        if x is False:return "false"
        if isinstance(x,LumaStructInstance): return x.name + "(" + ", ".join(f"{k} = {self.to_text(v)}" for k,v in x.fields.items()) + ")"
        if isinstance(x,LumaEnumValue): return str(x)
        if isinstance(x,dict): return "{" + ", ".join(f"{k}: {self.to_text(v)}" for k,v in x.items()) + "}"
        if isinstance(x,list): return "[" + ", ".join(self.to_text(v) for v in x) + "]"
        return str(x)
    def error(self,msg,node):
        raise RuntimeLumaError(msg,filename=self.filename,line=getattr(node,"line",1),column=getattr(node,"column",1),source=self.source)
    def run(self,program):
        try:
            self.execute_block(program.statements,self.env)
        except _Thrown as thrown:
            self.error(f"Uncaught error: {self.to_text(thrown.value)}",thrown.node)
    def execute_block(self,statements,env):
        old=self.env; self.env=env
        try:
            for stmt in statements:self.execute(stmt)
        finally:self.env=old
    def execute(self,n):
        if self.trace_hook is not None:
            self.trace_hook(n,self)
        try:
            if isinstance(n,A.Export):
                declaration=n.statement
                self.execute(declaration)
                self.exports[declaration.name]=self.env.get(declaration.name)
            elif isinstance(n,A.Import):
                is_std=n.module.startswith("std.")
                module=self.module_loader.import_module("std" if is_std and n.alias=="std" else n.module,n,self)
                if not (is_std and n.alias=="std" and "std" in self.env.values):
                    self.env.define(n.alias,module,True)
            elif isinstance(n,A.FromImport):
                module=self.module_loader.import_module(n.module,n,self)
                for original,alias in n.names:
                    if original not in module:self.error(f"Missing export {original} in module {n.module}",n)
                    self.env.define(alias,module[original],True)
            elif isinstance(n,A.TryCatch):
                try:
                    self.execute_block(n.body,Environment(self.env))
                except _Thrown as thrown:
                    if not n.has_catch: raise
                    local=Environment(self.env)
                    local.define(n.error_name,{"message":self.to_text(thrown.value),"kind":"ThrownError","line":getattr(thrown.node,"line",n.line)},True)
                    self.execute_block(n.catcher,local)
                except RuntimeLumaError as exc:
                    if not n.has_catch: raise
                    local=Environment(self.env)
                    local.define(n.error_name,{"message":exc.message,"kind":"RuntimeError","line":exc.line},True)
                    self.execute_block(n.catcher,local)
                finally:
                    self.execute_block(n.finalizer,Environment(self.env))
            elif isinstance(n,A.Throw):
                raise _Thrown(self.evaluate(n.value),n)
            elif isinstance(n,A.Match):
                value=self.evaluate(n.value)
                matched=False
                for case in n.cases:
                    wildcard=isinstance(case.pattern,A.Variable) and case.pattern.name=="_"
                    if wildcard or value==self.evaluate(case.pattern):
                        self.execute_block(case.body,Environment(self.env))
                        matched=True
                        break
                if not matched:
                    self.execute_block(n.otherwise,Environment(self.env))
            elif isinstance(n,A.Struct):
                methods={method.name:LumaFunction(method,self.env) for method in n.methods}
                self.env.define(n.name,LumaStructType(n.name,n.fields,methods),True)
            elif isinstance(n,A.Enum):
                self.env.define(n.name,LumaEnumType(n.name,tuple(n.variants)),True)
            elif isinstance(n,(A.TypeAlias,A.Interface)):
                # Compile-time declarations are consumed by the static checker.
                pass
            elif isinstance(n,A.Let): self.env.define(n.name,self.evaluate(n.value))
            elif isinstance(n,A.Constant): self.env.define(n.name,self.evaluate(n.value),True)
            elif isinstance(n,A.Assign): self.assign_target(n.target,n.op,self.evaluate(n.value),n)
            elif isinstance(n,A.Say): self.output(self.to_text(self.evaluate(n.value)))
            elif isinstance(n,A.ExprStmt): self.evaluate(n.expression)
            elif isinstance(n,A.If):
                for cond,body in n.branches:
                    if self.truthy(self.evaluate(cond)):
                        self.execute_block(body,Environment(self.env)); break
                else:self.execute_block(n.otherwise,Environment(self.env))
            elif isinstance(n,A.Function): self.env.define(n.name,LumaFunction(n,self.env))
            elif isinstance(n,A.Return):
                if not self.function_depth:self.error("return can only be used inside a function",n)
                raise _Return(None if n.value is None else self.evaluate(n.value))
            elif isinstance(n,A.Repeat):
                count=self.evaluate(n.count)
                if not isinstance(count,int) or isinstance(count,bool) or count<0 or count>self.MAX_ITERATIONS:self.error(f"repeat count must be an integer from 0 to {self.MAX_ITERATIONS}",n)
                self.loop_depth+=1
                try:
                    for _ in range(count):
                        try:self.execute_block(n.body,Environment(self.env))
                        except _Continue:continue
                        except _Break:break
                finally:self.loop_depth-=1
            elif isinstance(n,A.While):
                self.loop_depth+=1; steps=0
                try:
                    while self.truthy(self.evaluate(n.condition)):
                        steps+=1
                        if steps>self.MAX_ITERATIONS:self.error("while loop exceeded the safety limit of 1,000,000 iterations",n)
                        try:self.execute_block(n.body,Environment(self.env))
                        except _Continue:continue
                        except _Break:break
                finally:self.loop_depth-=1
            elif isinstance(n,A.Break):
                if not self.loop_depth:self.error("break can only be used inside a loop",n)
                raise _Break()
            elif isinstance(n,A.Continue):
                if not self.loop_depth:self.error("continue can only be used inside a loop",n)
                raise _Continue()
            elif isinstance(n,(A.Struct,A.Enum,A.Match,A.TryCatch,A.Throw)):
                self.error(f"{type(n).__name__} is not yet supported by the integrated interpreter",n)
            else:self.error(f"Unknown statement {type(n).__name__}",n)
        except RuntimeLumaError as exc:
            if exc.filename == "<source>" and not exc.source: self.error(exc.message,n)
            raise
        except (TypeError,ValueError,IndexError,KeyError,ZeroDivisionError,OverflowError) as exc:
            self.error(str(exc),n)
    def truthy(self,x): return bool(x)
    def evaluate(self,n):
        try:
            if isinstance(n,A.Literal):return n.value
            if isinstance(n,A.Variable):return self.env.get(n.name)
            if isinstance(n,A.Interpolated):
                out=""; s=n.value; i=0
                while i<len(s):
                    if s[i]=="{" and "}" in s[i+1:]:
                        j=s.index("}",i+1); name=s[i+1:j].strip()
                        if not name: self.error("Empty interpolation expression",n)
                        parts=name.split(".")
                        try:
                            value=self.env.get(parts[0])
                            for part in parts[1:]: value=self.get_property(value,part,n)
                        except RuntimeLumaError:
                            # Unknown brace expressions are preserved so route patterns such as /users/{id} remain literal.
                            out+="{"+name+"}"; i=j+1; continue
                        out+=self.to_text(value); i=j+1
                    else:out+=s[i];i+=1
                return out
            if isinstance(n,A.ListLiteral):return [self.evaluate(x) for x in n.items]
            if isinstance(n,A.ObjectLiteral):return {k:self.evaluate(v) for k,v in n.entries}
            if isinstance(n,A.Unary):
                v=self.evaluate(n.right)
                if n.op=="MINUS":
                    self.require_number(v,n); return -v
                return not self.truthy(v)
            if isinstance(n,A.Binary):
                a=self.evaluate(n.left)
                if n.op=="AND":return self.truthy(a) and self.truthy(self.evaluate(n.right))
                if n.op=="OR":return self.truthy(a) or self.truthy(self.evaluate(n.right))
                b=self.evaluate(n.right)
                if n.op=="PLUS":
                    if type(a) is type(b) and isinstance(a,(str,list)):return a+b
                    if self.is_number(a) and self.is_number(b):return a+b
                    self.error("'+' requires two numbers, two strings, or two lists",n)
                if n.op in ("MINUS","STAR","SLASH","PERCENT","POWER"):
                    self.require_number(a,n);self.require_number(b,n)
                    if n.op=="MINUS":return a-b
                    if n.op=="STAR":return a*b
                    if n.op=="SLASH":
                        if b==0:self.error("Division by zero",n)
                        return a/b
                    if n.op=="PERCENT":
                        if b==0:self.error("Division by zero",n)
                        return a%b
                    return a**b
                if n.op in ("EQ","NE"):return (a==b) if n.op=="EQ" else (a!=b)
                if n.op in ("LT","LE","GT","GE"):
                    if not (self.is_number(a) and self.is_number(b)) and not (isinstance(a,str) and isinstance(b,str)):self.error("Comparison requires two numbers or two strings",n)
                    return {"LT":lambda:a<b,"LE":lambda:a<=b,"GT":lambda:a>b,"GE":lambda:a>=b}[n.op]()
            if isinstance(n,A.Get):return self.get_property(self.evaluate(n.obj),n.name,n)
            if isinstance(n,A.Index):return self.get_index(self.evaluate(n.obj),self.evaluate(n.index),n)
            if isinstance(n,A.Call):
                fn=self.evaluate(n.callee)
                args=[self.evaluate(a) for a in n.args]
                named=[(name,self.evaluate(value)) for name,value in n.named_args]
                if isinstance(fn,LumaStructType):
                    parameters=[name for name,_ in fn.fields]
                    if len(args)>len(parameters):
                        self.error(f"Struct {fn.name} received too many positional field values",n)
                    supplied={parameters[index]:value for index,value in enumerate(args)}
                    for name,value in named:
                        if name not in parameters:
                            self.error(f"Struct {fn.name} has no field '{name}'",n)
                        if name in supplied:
                            self.error(f"Field '{name}' was supplied more than once",n)
                        supplied[name]=value
                    missing=[name for name in parameters if name not in supplied]
                    if missing:
                        self.error(f"Struct {fn.name} is missing field '{missing[0]}'",n)
                    return fn.construct({name:supplied[name] for name in parameters})
                if isinstance(fn,BoundMethod) and fn.declaration is not None:
                    try:return self._invoke_struct_method(fn.declaration,fn.receiver,args,named)
                    except RuntimeLumaError as exc:self.error(exc.message,n)
                if isinstance(fn,LumaFunction):
                    decl=fn.declaration
                    parameters=[name for name,_ in decl.params]
                    if len(args)>len(parameters):
                        self.error(f"Function '{decl.name}' received too many positional arguments",n)
                    supplied={parameters[index]:value for index,value in enumerate(args)}
                    for name,value in named:
                        if name not in parameters:
                            self.error(f"Function '{decl.name}' has no parameter '{name}'",n)
                        if name in supplied:
                            self.error(f"Parameter '{name}' was supplied more than once",n)
                        supplied[name]=value
                    missing=[name for name,default in decl.params if default is None and name not in supplied]
                    if missing:
                        self.error(f"Function '{decl.name}' is missing argument '{missing[0]}'",n)
                    local=Environment(fn.closure)
                    for name,default in decl.params:
                        value=supplied[name] if name in supplied else self.evaluate_in(default,local)
                        local.define(name,value)
                    self.function_depth+=1
                    enclosing_loop_depth=self.loop_depth
                    self.loop_depth=0
                    try:
                        try:self.execute_block(decl.body,local)
                        except _Return as r:return r.value
                        return None
                    finally:
                        self.loop_depth=enclosing_loop_depth
                        self.function_depth-=1
                if named:
                    self.error(f"Named arguments are only supported for user-defined LUMA functions, not {self.type_name(fn)}",n)
                if isinstance(fn,(NativeFunction,BoundMethod)):
                    try:return fn.call(args)
                    except Exception as exc:self.error(str(exc),n)
                self.error(f"Value of type {self.type_name(fn)} is not callable",n)
            self.error(f"Unknown expression {type(n).__name__}",n)
        except RuntimeLumaError as exc:
            if exc.filename == "<source>" and not exc.source: self.error(exc.message,n)
            raise
        except (TypeError,ValueError,IndexError,KeyError,ZeroDivisionError,OverflowError) as exc:self.error(str(exc),n)
    def evaluate_in(self,node,env):
        old=self.env;self.env=env
        try:return self.evaluate(node)
        finally:self.env=old
    @staticmethod
    def is_number(x):return isinstance(x,(int,float)) and not isinstance(x,bool)
    def require_number(self,x,n):
        if not self.is_number(x):self.error(f"Expected number, got {self.type_name(x)}",n)
    def get_index(self,obj,index,n):
        if isinstance(obj,(list,str)):
            if not isinstance(index,int) or isinstance(index,bool):self.error("List and string indexes must be integers",n)
            try:return obj[index]
            except IndexError:self.error(f"Index {index} is out of range",n)
        if isinstance(obj,dict):
            if not isinstance(index,str):self.error("Object keys must be strings",n)
            if index not in obj:self.error(f"Object has no key {index!r}",n)
            return obj[index]
        self.error(f"Values of type {self.type_name(obj)} cannot be indexed",n)
    def _invoke_struct_method(self,fn,receiver,args,named=None):
        declaration=fn.declaration
        named_items=[] if named is None else (list(named.items()) if isinstance(named,dict) else list(named))
        parameters=[name for name,_ in declaration.params]
        if len(args)>len(parameters):
            raise RuntimeLumaError(f"Method '{declaration.name}' received too many positional arguments")
        supplied={parameters[index]:value for index,value in enumerate(args)}
        for name,value in named_items:
            if name not in parameters:
                raise RuntimeLumaError(f"Method '{declaration.name}' has no parameter '{name}'")
            if name in supplied:
                raise RuntimeLumaError(f"Parameter '{name}' was supplied more than once")
            supplied[name]=value
        missing=[name for name,default in declaration.params if default is None and name not in supplied]
        if missing:
            raise RuntimeLumaError(f"Method '{declaration.name}' is missing argument '{missing[0]}'")
        local=Environment(fn.closure)
        local.define("self",receiver,True)
        for name,default in declaration.params:
            value=supplied[name] if name in supplied else self.evaluate_in(default,local)
            local.define(name,value)
        self.function_depth+=1
        enclosing_loop_depth=self.loop_depth
        self.loop_depth=0
        try:
            try:self.execute_block(declaration.body,local)
            except _Return as result:return result.value
            return None
        finally:
            self.loop_depth=enclosing_loop_depth
            self.function_depth-=1

    def get_property(self,obj,name,n):
        if isinstance(obj,LumaStructInstance) and name in obj.methods:
            method=obj.methods[name]
            declaration=method.declaration
            required=sum(1 for _,default in declaration.params if default is None)
            return BoundMethod(name,obj,lambda receiver,*args:self._invoke_struct_method(method,receiver,args),required,len(declaration.params),method)
        if isinstance(obj,(LumaStructInstance,LumaEnumType)):
            try:return obj.luma_property(name)
            except AttributeError as exc:self.error(str(exc),n)
        if isinstance(obj,dict):
            if name not in obj:self.error(f"Object has no property '{name}'",n)
            return obj[name]
        if name=="length" and isinstance(obj,(list,str)):return len(obj)
        methods={
            "add":(lambda xs,v:(xs.append(v),None)[1],1,1),"remove":(lambda xs,v:(xs.remove(v),None)[1],1,1),
            "pop":(lambda xs:xs.pop(),0,0),"clear":(lambda xs:(xs.clear(),None)[1],0,0),
            "upper":(lambda s:s.upper(),0,0),"lower":(lambda s:s.lower(),0,0),"trim":(lambda s:s.strip(),0,0),
            "contains":(lambda x,v:v in x,1,1),"replace":(lambda s,a,b:s.replace(str(a),str(b)),2,2),
            "append":(lambda xs,v:(xs.append(v),None)[1],1,1),
        }
        if isinstance(obj,list) and name in ("add","remove","pop","clear","contains","append"):
            fn,lo,hi=methods[name];return BoundMethod(name,obj,fn,lo,hi)
        if isinstance(obj,str) and name in ("upper","lower","trim","contains","replace"):
            fn,lo,hi=methods[name];return BoundMethod(name,obj,fn,lo,hi)
        if hasattr(obj,"luma_property"):
            try:return obj.luma_property(name)
            except AttributeError:pass
        self.error(f"Type {self.type_name(obj)} has no property or method '{name}'",n)
    def assign_target(self,target,op,value,n):
        old=None
        if op!="EQUAL":old=self.read_target(target,n)
        if op!="EQUAL":
            base={"PLUS_EQUAL":"PLUS","MINUS_EQUAL":"MINUS","STAR_EQUAL":"STAR","SLASH_EQUAL":"SLASH","POWER_EQUAL":"POWER"}[op]
            fake=A.Binary(n.line,n.column,A.Literal(n.line,n.column,old),base,A.Literal(n.line,n.column,value)); value=self.evaluate(fake)
        if isinstance(target,A.Variable):self.env.assign(target.name,value);return
        if isinstance(target,A.Get):
            obj=self.evaluate(target.obj)
            if isinstance(obj,dict):
                obj[target.name]=value;return
            if hasattr(obj,"luma_set_property"):
                try:obj.luma_set_property(target.name,value);return
                except (AttributeError,TypeError,ValueError) as exc:self.error(str(exc),n)
            self.error("Only objects with writable properties can be assigned",n)
        if isinstance(target,A.Index):
            obj=self.evaluate(target.obj);idx=self.evaluate(target.index)
            if isinstance(obj,list):
                if not isinstance(idx,int) or isinstance(idx,bool):self.error("List indexes must be integers",n)
                try:obj[idx]=value
                except IndexError:self.error(f"Index {idx} is out of range",n)
                return
            if isinstance(obj,dict):
                if not isinstance(idx,str):self.error("Object keys must be strings",n)
                obj[idx]=value;return
            self.error("This value does not support indexed assignment",n)
        self.error("Invalid assignment target",n)
    def read_target(self,target,n):
        if isinstance(target,A.Variable):return self.env.get(target.name)
        if isinstance(target,A.Get):return self.get_property(self.evaluate(target.obj),target.name,n)
        if isinstance(target,A.Index):return self.get_index(self.evaluate(target.obj),self.evaluate(target.index),n)
        self.error("Invalid assignment target",n)

    def invoke_luma(self,fn,args):
        if not isinstance(fn,LumaFunction):raise TypeError("Expected a LUMA function")
        decl=fn.declaration;required=sum(1 for _,d in decl.params if d is None)
        if not required<=len(args)<=len(decl.params):raise ValueError(f"Function {decl.name} expects {required}..{len(decl.params)} argument(s), got {len(args)}")
        local=Environment(fn.closure)
        for i,(name,default) in enumerate(decl.params):local.define(name,args[i] if i<len(args) else self.evaluate_in(default,local))
        self.function_depth+=1;old_loop=self.loop_depth;self.loop_depth=0
        try:
            try:self.execute_block(decl.body,local)
            except _Return as r:return r.value
            return None
        finally:self.loop_depth=old_loop;self.function_depth-=1
