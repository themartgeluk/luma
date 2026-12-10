"""Native compiler: shared LUMA frontend -> IR -> C11 -> host executable."""
from __future__ import annotations
import json, os, re, shutil, subprocess, tempfile
from pathlib import Path
from .ir import IRModule, lower_program, optimize

class CompileError(Exception): pass

class CBackend:
    """Strict scalar backend. Unsupported IR is rejected, never approximated."""
    def __init__(self,module:IRModule,debug=False):
        self.module=module;self.debug=debug;self.lines=[];self.indent=0;self.scopes=[{}];self.counter=0;self.loop_depth=0
    def emit(self,line=""): self.lines.append("    "*self.indent+line)
    def fail(self,node,message): raise CompileError(f"{self.module.source}:{node.line}:{node.column}: native compiler: {message}")
    @staticmethod
    def c_name(name): return "luma_v_"+re.sub(r"[^A-Za-z0-9_]","_",name)
    def lookup(self,node,name):
        for scope in reversed(self.scopes):
            if name in scope:return scope[name][0]
        self.fail(node,f"undefined variable '{name}'")
    def kind(self,node,name):
        for scope in reversed(self.scopes):
            if name in scope:return scope[name][1]
        self.fail(node,f"undefined variable '{name}'")
    def expr(self,node):
        if node.op=="literal":
            value=node.args[0]
            if value is None:return "0","nil"
            if isinstance(value,bool):return ("1" if value else "0"),"bool"
            if isinstance(value,(int,float)) and not isinstance(value,bool):return repr(value),"number"
            if isinstance(value,str):return json.dumps(value,ensure_ascii=True),"string"
        if node.op=="load":
            name=node.args[0];return self.lookup(node,name),self.kind(node,name)
        if node.op=="unary":
            value,kind=self.expr(node.children[0])
            if node.args[0]=="MINUS" and kind=="number":return f"(-({value}))","number"
            if node.args[0]=="NOT" and kind in ("bool","number"):return f"(!({value}))","bool"
            self.fail(node,"unsupported unary operand type")
        if node.op=="binary":
            left,lk=self.expr(node.children[0]);right,rk=self.expr(node.children[1]);op=node.args[0]
            if op in ("PLUS","MINUS","STAR","SLASH","PERCENT","POWER"):
                if lk!="number" or rk!="number":self.fail(node,"arithmetic currently requires numeric operands")
                if op=="SLASH":return f"luma_div((double)({left}),(double)({right}),{node.line})","number"
                if op=="PERCENT":self.fail(node,"remainder (%) is not yet supported by the native backend")
                if op=="POWER":return f"pow((double)({left}),(double)({right}))","number"
                symbol={"PLUS":"+","MINUS":"-","STAR":"*"}[op]
                return f"(({left}) {symbol} ({right}))","number"
            if op in ("EQ","NE","LT","LE","GT","GE"):
                if lk!=rk:self.fail(node,"comparison operands must have the same type")
                symbol={"EQ":"==","NE":"!=","LT":"<","LE":"<=","GT":">","GE":">="}[op]
                if lk=="string":return f"(strcmp({left},{right}) {symbol} 0)","bool"
                if lk not in ("number","bool","nil"):self.fail(node,"unsupported comparison type")
                return f"(({left}) {symbol} ({right}))","bool"
            if op in ("AND","OR"):
                if lk not in ("bool","number") or rk not in ("bool","number"):self.fail(node,"logical operators require booleans or numbers")
                return f"(({left}) {'&&' if op=='AND' else '||'} ({right}))","bool"
        self.fail(node,f"expression '{node.op}' is not supported by the native backend")
    def block(self,node):
        self.emit("{");self.indent+=1;self.scopes.append({})
        for child in node.children:self.stmt(child)
        self.scopes.pop();self.indent-=1;self.emit("}")
    def stmt(self,node):
        if self.debug:self.emit(f"#line {node.line} {json.dumps(self.module.source)}")
        if node.op in ("type_alias","interface_decl"):return
        if node.op in ("define","const"):
            name=node.args[0];value,kind=self.expr(node.children[0])
            if name in self.scopes[-1]:self.fail(node,f"'{name}' is already defined in this scope")
            ctype={"number":"double","bool":"int","string":"const char *","nil":"int"}.get(kind)
            if not ctype:self.fail(node,"unsupported value type")
            cname=self.c_name(name);self.scopes[-1][name]=(cname,kind);self.emit(f"{ctype} {cname} = {value};");return
        if node.op=="assign":
            target=node.children[0]
            if target.op!="load":self.fail(node,"only variable assignment is supported")
            name=target.args[0];cname=self.lookup(node,name);kind=self.kind(node,name);value,vkind=self.expr(node.children[1])
            if kind!=vkind:self.fail(node,"assignment cannot change a variable's native type")
            op=node.args[0]
            if op=="EQUAL":self.emit(f"{cname} = {value};");return
            symbol={"PLUS_EQUAL":"+","MINUS_EQUAL":"-","STAR_EQUAL":"*","SLASH_EQUAL":"/"}.get(op)
            if kind!="number" or symbol is None:self.fail(node,"this compound assignment is unsupported")
            if op=="SLASH_EQUAL":self.emit(f"{cname} = luma_div({cname},{value},{node.line});")
            else:self.emit(f"{cname} {symbol}= {value};")
            return
        if node.op=="print":
            value,kind=self.expr(node.children[0])
            if kind=="bool":self.emit(f'printf("%s\\n",({value}) ? "true" : "false");')
            elif kind=="nil":self.emit('printf("nil\\n");')
            elif kind=="number":self.emit(f'printf("%.15g\\n",(double)({value}));')
            elif kind=="string":self.emit(f'printf("%s\\n",{value});')
            else:self.fail(node,"cannot print this value type")
            return
        if node.op=="evaluate":self.expr(node.children[0]);return
        if node.op=="branch":
            count=node.args[0]
            for i in range(count):
                cond,body=node.children[2*i:2*i+2];value,kind=self.expr(cond)
                if kind not in ("bool","number"):self.fail(cond,"if condition must be boolean or numeric")
                self.emit(("if" if i==0 else "else if")+f" ({value})");self.block(body)
            otherwise=node.children[-1]
            if otherwise.children:self.emit("else");self.block(otherwise)
            return
        if node.op=="while":
            cond,body=node.children;value,kind=self.expr(cond)
            if kind not in ("bool","number"):self.fail(cond,"while condition must be boolean or numeric")
            self.counter+=1;steps=f"luma_steps_{self.counter}"
            self.emit(f"long long {steps}=0;");self.emit(f"while ({value})");self.emit("{")
            self.loop_depth+=1;self.indent+=1;self.emit(f"if (++{steps} > 1000000) luma_loop_error({node.line});")
            self.scopes.append({})
            for child in body.children:self.stmt(child)
            self.scopes.pop();self.indent-=1;self.loop_depth-=1;self.emit("}");return
        if node.op=="repeat":
            count,body=node.children;value,kind=self.expr(count)
            if kind!="number":self.fail(count,"repeat count must be numeric")
            self.counter+=1;index=f"luma_index_{self.counter}"
            self.emit(f"long long luma_limit_{self.counter}=luma_repeat_count((double)({value}),{node.line});")
            self.emit(f"for (long long {index}=0; {index} < luma_limit_{self.counter}; ++{index})")
            self.loop_depth+=1;self.block(body);self.loop_depth-=1;return
        if node.op in ("break","continue"):
            if not self.loop_depth:self.fail(node,f"{node.op} outside a loop")
            self.emit(node.op+";");return
        if node.op=="block":self.block(node);return
        self.fail(node,f"'{node.op}' is not supported by the native backend")
    def generate(self):
        self.emit("/* Generated by LUMA; standalone C11 translation unit. */")
        self.emit("#include <stdio.h>");self.emit("#include <stdlib.h>");self.emit("#include <string.h>");self.emit("#include <math.h>")
        self.emit('static double luma_div(double a,double b,int line){if(b==0.0){fprintf(stderr,"LUMA runtime error at line %d: division by zero\\n",line);exit(70);}return a/b;}')
        self.emit('static void luma_loop_error(int line){fprintf(stderr,"LUMA runtime error at line %d: loop exceeded 1000000 iterations\\n",line);exit(70);}')
        self.emit('static long long luma_repeat_count(double n,int line){if(!isfinite(n)||n<0||n>1000000||floor(n)!=n){fprintf(stderr,"LUMA runtime error at line %d: repeat count must be an integer from 0 to 1000000\\n",line);exit(70);}return (long long)n;}')
        self.emit("int main(void)");self.emit("{");self.indent+=1
        for node in self.module.body:self.stmt(node)
        self.emit("return 0;");self.indent-=1;self.emit("}")
        return "\n".join(self.lines)+"\n"

def find_c_compiler():
    for candidate in (os.environ.get("CC"),"clang","gcc","cc"):
        if candidate and shutil.which(candidate):return candidate
    raise CompileError("No C compiler found. Install Clang or GCC and ensure 'cc', 'clang', or 'gcc' is on PATH.")

def compile_file(source_path,output=None,mode="debug",target="native"):
    if target!="native":raise CompileError(f"Unsupported target '{target}'. Only --target native is available.")
    path=Path(source_path).resolve();source=path.read_text(encoding="utf-8")
    from .lexer import lex
    from .parser import parse
    from .errors import LumaError
    try:program=parse(lex(source,str(path)),source,str(path))
    except LumaError:raise
    from . import ast_nodes as A
    def has_unsupported(node):
        if isinstance(node,(A.Struct,A.Enum,A.Match,A.TryCatch,A.Throw)):return True
        if isinstance(node,A.Export):return has_unsupported(node.statement)
        if isinstance(node,A.If):
            return any(has_unsupported(child) for _,body in node.branches for child in body) or any(has_unsupported(child) for child in node.otherwise)
        if isinstance(node,(A.Function,A.While,A.Repeat)):
            return any(has_unsupported(child) for child in node.body)
        return False
    def has_generic_function(node):
        if isinstance(node,A.Function):return bool(node.generic_params) or any(has_generic_function(child) for child in node.body)
        if isinstance(node,A.Export):return has_generic_function(node.statement)
        if isinstance(node,A.If):return any(has_generic_function(child) for _,body in node.branches for child in body) or any(has_generic_function(child) for child in node.otherwise)
        if isinstance(node,(A.While,A.Repeat)):return any(has_generic_function(child) for child in node.body)
        return False
    if any(has_generic_function(node) for node in program.statements):
        raise CompileError(f"{path}: native compiler: generic functions are not yet supported; run with the interpreter instead.")
    if any(has_unsupported(node) for node in program.statements):
        raise CompileError(f"{path}: native compiler: struct, enum, match, and structured error-handling features are not yet supported; run with the interpreter instead.")
    module=optimize(lower_program(program,path.stem,str(path)),mode)
    generated=CBackend(module,debug=(mode=="debug")).generate()
    compiler=find_c_compiler();suffix=".exe" if os.name=="nt" else ""
    destination=Path(output) if output else Path("dist")/(path.stem+suffix)
    destination.parent.mkdir(parents=True,exist_ok=True)
    flags=["-std=c11","-Wall","-Wextra"]
    flags += ["-O2","-DNDEBUG"] if mode=="release" else ["-O0","-g"]
    if mode=="debug":
        c_dir=destination.parent/".luma";c_dir.mkdir(parents=True,exist_ok=True)
        c_file=c_dir/(destination.name+".c")
        c_file.write_text(generated,encoding="utf-8")
        result=subprocess.run([compiler,*flags,str(c_file),"-lm","-o",str(destination.resolve())],capture_output=True,text=True)
        if result.returncode:raise CompileError("Native C compilation failed:\\n"+(result.stderr.strip() or result.stdout.strip()))
    else:
        with tempfile.TemporaryDirectory(prefix="luma-build-") as temp:
            c_file=Path(temp)/"program.c";c_file.write_text(generated,encoding="utf-8")
            result=subprocess.run([compiler,*flags,str(c_file),"-lm","-o",str(destination.resolve())],capture_output=True,text=True)
            if result.returncode:raise CompileError("Native C compilation failed:\\n"+(result.stderr.strip() or result.stdout.strip()))
    return destination.resolve()

def clean_build():
    path=Path("dist")
    if path.exists():shutil.rmtree(path)
    return path

def run_executable(name):
    path=Path(name)
    if not path.exists():
        candidate=Path("dist")/(name+(".exe" if os.name=="nt" and not name.endswith(".exe") else ""))
        if candidate.exists():path=candidate
    if not path.exists():raise CompileError(f"Executable not found: {name}. Build it first with 'luma build'.")
    return subprocess.run([str(path.resolve())]).returncode
