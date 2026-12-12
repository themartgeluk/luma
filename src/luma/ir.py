"""Source-independent, source-mapped LUMA intermediate representation."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from . import ast_nodes as A

@dataclass(slots=True)
class IR:
    op: str
    args: tuple[Any, ...] = ()
    children: list["IR"] = field(default_factory=list)
    line: int = 1
    column: int = 1

@dataclass(slots=True)
class IRModule:
    name: str
    body: list[IR]
    source: str = "<source>"

def lower(node) -> IR:
    """Lower parser AST nodes into syntax-independent operation records."""
    line=getattr(node,"line",1); column=getattr(node,"column",1)
    if isinstance(node, (A.TypeAlias, A.Interface)):
        # Static declarations have no runtime representation.
        return IR("block", children=[], line=line, column=column)
    if isinstance(node, (A.Struct, A.Enum, A.Match, A.TryCatch, A.Throw)):
        if isinstance(node, (A.TryCatch, A.Throw)):
            raise ValueError("structured error-handling is not yet supported by the native compiler")
        raise ValueError(f"{type(node).__name__} is not yet supported by the native compiler")
    if isinstance(node,A.Program): return IR("module",children=[lower(x) for x in node.statements])
    if isinstance(node,(A.Let,A.Constant)): return IR("const" if isinstance(node,A.Constant) else "define",(node.name,),[lower(node.value)],line,column)
    if isinstance(node,A.Assign): return IR("assign",(node.op,),[lower(node.target),lower(node.value)],line,column)
    if isinstance(node,A.Say): return IR("print",children=[lower(node.value)],line=line,column=column)
    if isinstance(node,A.ExprStmt): return IR("evaluate",children=[lower(node.expression)],line=line,column=column)
    if isinstance(node,A.If):
        children=[]
        for cond,body in node.branches:
            children.extend((lower(cond),IR("block",children=[lower(x) for x in body],line=line,column=column)))
        children.append(IR("block",children=[lower(x) for x in node.otherwise],line=line,column=column))
        return IR("branch",(len(node.branches),),children,line,column)
    if isinstance(node,A.While): return IR("while",children=[lower(node.condition),IR("block",children=[lower(x) for x in node.body],line=line,column=column)],line=line,column=column)
    if isinstance(node,A.Repeat): return IR("repeat",children=[lower(node.count),IR("block",children=[lower(x) for x in node.body],line=line,column=column)],line=line,column=column)
    if isinstance(node,A.Break): return IR("break",line=line,column=column)
    if isinstance(node,A.Continue): return IR("continue",line=line,column=column)
    if isinstance(node,A.Literal): return IR("literal",(node.value,),line=line,column=column)
    if isinstance(node,A.Interpolated): return IR("interpolated",(node.value,),line=line,column=column)
    if isinstance(node,A.Variable): return IR("load",(node.name,),line=line,column=column)
    if isinstance(node,A.Unary): return IR("unary",(node.op,),[lower(node.right)],line,column)
    if isinstance(node,A.Binary): return IR("binary",(node.op,),[lower(node.left),lower(node.right)],line,column)
    if isinstance(node,A.ListLiteral): return IR("list",children=[lower(x) for x in node.items],line=line,column=column)
    if isinstance(node,A.ObjectLiteral): return IR("object",tuple(k for k,_ in node.entries),[lower(v) for _,v in node.entries],line,column)
    if isinstance(node,A.Call):
        if node.named_args:
            raise ValueError("named arguments are not yet supported by the native compiler")
        return IR("call",children=[lower(node.callee),*[lower(x) for x in node.args]],line=line,column=column)
    if isinstance(node,A.Get): return IR("property",(node.name,),[lower(node.obj)],line,column)
    if isinstance(node,A.Index): return IR("index",children=[lower(node.obj),lower(node.index)],line=line,column=column)
    if isinstance(node,A.Function):
        if node.generic_params:
            raise ValueError("generic functions are not yet supported by the native compiler")
        return IR("function",(node.name,tuple((name,default is not None) for name,default in node.params)),[IR("block",children=[lower(x) for x in node.body],line=line,column=column)],line,column)
    if isinstance(node,A.Return): return IR("return",children=[] if node.value is None else [lower(node.value)],line=line,column=column)
    if isinstance(node,A.Export): return IR("export",children=[lower(node.statement)],line=line,column=column)
    if isinstance(node,A.Import): return IR("import",(node.module,node.alias),line=line,column=column)
    if isinstance(node,A.FromImport): return IR("from_import",(node.module,tuple(node.names)),line=line,column=column)
    raise ValueError(f"No IR lowering rule for {type(node).__name__}")

def lower_program(program, name="main", source="<source>") -> IRModule:
    root=lower(program)
    return IRModule(name,root.children,source)

def _number(value): return isinstance(value,(int,float)) and not isinstance(value,bool)

def optimize(module: IRModule, level="release") -> IRModule:
    """Apply conservative constant folding and local unreachable-tail removal."""
    def fold(n):
        n.children=[fold(c) for c in n.children]
        if n.op=="unary" and n.children and n.children[0].op=="literal":
            value=n.children[0].args[0]
            if n.args[0]=="MINUS" and _number(value): return IR("literal",(-value,),line=n.line,column=n.column)
            if n.args[0]=="NOT": return IR("literal",(not bool(value),),line=n.line,column=n.column)
        if n.op=="binary" and len(n.children)==2 and all(c.op=="literal" for c in n.children):
            a,b=(c.args[0] for c in n.children)
            try:
                arithmetic={"PLUS":lambda:a+b,"MINUS":lambda:a-b,"STAR":lambda:a*b,"SLASH":lambda:a/b,"PERCENT":lambda:a%b,"POWER":lambda:a**b}
                comparisons={"EQ":lambda:a==b,"NE":lambda:a!=b,"LT":lambda:a<b,"LE":lambda:a<=b,"GT":lambda:a>b,"GE":lambda:a>=b,"AND":lambda:bool(a) and bool(b),"OR":lambda:bool(a) or bool(b)}
                if n.args[0] in arithmetic and _number(a) and _number(b):
                    value=arithmetic[n.args[0]]()
                    if _number(value): return IR("literal",(value,),line=n.line,column=n.column)
                if n.args[0] in comparisons:
                    return IR("literal",(comparisons[n.args[0]](),),line=n.line,column=n.column)
            except (ArithmeticError,TypeError,ValueError,OverflowError): pass
        if n.op=="branch":
            count=n.args[0]
            for i in range(count):
                cond,body=n.children[2*i:2*i+2]
                if cond.op=="literal":
                    if bool(cond.args[0]): return body
                    continue
                break
        if n.op=="block":
            out=[]
            for child in n.children:
                out.append(child)
                if child.op in ("return","break","continue"): break
            n.children=out
        return n
    module.body=[fold(n) for n in module.body]
    return module
