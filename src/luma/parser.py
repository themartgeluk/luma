from __future__ import annotations
from .errors import ParseError
from .tokens import Token
from . import ast_nodes as A

class Parser:
    PRECEDENCE={"OR":1,"AND":2,"EQ":3,"NE":3,"LT":3,"LE":3,"GT":3,"GE":3,"PLUS":4,"MINUS":4,"STAR":5,"SLASH":5,"PERCENT":5,"POWER":6}
    ASSIGNMENTS={"EQUAL","PLUS_EQUAL","MINUS_EQUAL","STAR_EQUAL","SLASH_EQUAL","POWER_EQUAL"}
    def __init__(self,tokens:list[Token],source:str="",filename:str="<source>"):self.tokens=tokens;self.i=0;self.source=source;self.filename=filename
    def peek(self):return self.tokens[min(self.i,len(self.tokens)-1)]
    def at(self,*k):return self.peek().kind in k
    def take(self):t=self.peek();self.i+=1;return t
    def match(self,*k):return self.take() if self.at(*k) else None
    def fail(self,msg,t=None):
        t=t or self.peek();raise ParseError(msg,filename=self.filename,line=t.line,column=t.column,source=self.source)
    def expect(self,k):
        t=self.match(k)
        if not t:self.fail(f"Expected {k.lower().replace('_',' ')}")
        return t
    def separators(self):
        while self.match("NEWLINE"):pass
    def dotted_name(self):
        parts=[self.expect("IDENT").value]
        while self.match("DOT"):parts.append(self.expect("IDENT").value)
        return ".".join(parts)
    def parse_type(self):
        parts=[self.type_primary()]
        while self.match("PIPE"):parts.append(self.type_primary())
        return " | ".join(parts)
    def type_primary(self):
        name=self.expect("IDENT").value
        if self.match("LT"):
            args=[self.parse_type()]
            while self.match("COMMA"):args.append(self.parse_type())
            self.expect("GT")
            name += "<" + ", ".join(args) + ">"
        if self.match("QUESTION"):name += "?"
        return name
    def parse(self):
        body=self.block(("EOF",));self.expect("EOF");return A.Program(1,1,body)
    def block(self,stops):
        out=[];self.separators()
        while not self.at(*stops):
            if self.at("EOF"):self.fail("Unexpected end of file; expected 'end'")
            out.append(self.statement())
            if not self.at(*stops,"EOF","NEWLINE"):self.fail("Expected a newline after statement")
            self.separators()
        return out
    def statement(self):
        t=self.peek()
        if self.match("EXPORT"):
            inner=self.statement()
            if not isinstance(inner,(A.Function,A.Constant,A.Let,A.Struct,A.Enum)):self.fail("export must precede function, constant, or let",t)
            return A.Export(t.line,t.column,inner)
        if self.match("IMPORT"):
            module=self.dotted_name();alias="std" if module.startswith("std.") else module.split(".")[-1]
            if self.match("AS"):alias=self.expect("IDENT").value
            return A.Import(t.line,t.column,module,alias)
        if self.match("FROM"):
            module=self.dotted_name();self.expect("IMPORT");names=[]
            while True:
                name=self.expect("IDENT").value;alias=name
                if self.match("AS"):alias=self.expect("IDENT").value
                names.append((name,alias))
                if not self.match("COMMA"):break
            return A.FromImport(t.line,t.column,module,names)
        if self.match("TRY"):
            body=self.block(("CATCH","FINALLY","END"))
            error_name="error";catcher=[];finalizer=[];has_catch=False
            if self.match("CATCH"):
                has_catch=True
                if self.at("IDENT"):error_name=self.take().value
                catcher=self.block(("FINALLY","END"))
            if self.match("FINALLY"):
                finalizer=self.block(("END",))
            self.expect("END")
            if not has_catch and not finalizer:self.fail("try requires catch or finally",t)
            return A.TryCatch(t.line,t.column,body,error_name,catcher,finalizer,has_catch)
        if self.match("THROW"):
            return A.Throw(t.line,t.column,self.expression())
        if self.match("MATCH"):
            value=self.expression()
            self.separators()
            cases=[]
            while self.match("CASE"):
                case_token=self.tokens[self.i-1]
                pattern=self.expression()
                body=self.block(("CASE","OTHERWISE","END"))
                cases.append(A.MatchCase(case_token.line,case_token.column,pattern,body))
            otherwise=[]
            if self.match("OTHERWISE"):
                otherwise=self.block(("END",))
            self.expect("END")
            if not cases:self.fail("match requires at least one case",t)
            return A.Match(t.line,t.column,value,cases,otherwise)
        if self.match("INTERFACE"):
            name=self.expect("IDENT");methods=[]
            self.separators()
            while not self.at("END","EOF"):
                if not self.at("FUNCTION"):self.fail("Interfaces may only declare function signatures")
                method=self.statement()
                if method.body:self.fail(f"Interface method '{method.name}' cannot contain a body",method)
                if any(existing[0]==method.name for existing in methods):self.fail(f"Duplicate interface method '{method.name}'",method)
                methods.append((method.name,[(param,method.param_types[index]) for index,(param,_) in enumerate(method.params)],method.return_type))
                self.separators()
            self.expect("END")
            if not methods:self.fail("An interface must require at least one method",name)
            return A.Interface(t.line,t.column,name.value,methods)
        if self.match("STRUCT"):
            name=self.expect("IDENT");interfaces=[]
            if self.match("IMPLEMENTS"):
                while True:
                    interface_name=self.expect("IDENT").value
                    if interface_name in interfaces:self.fail(f"Duplicate interface '{interface_name}'",name)
                    interfaces.append(interface_name)
                    if not self.match("COMMA"):break
            fields=[];methods=[]
            self.separators()
            while not self.at("END","EOF"):
                if self.at("FUNCTION"):
                    method=self.statement()
                    if any(existing.name==method.name for existing in methods):
                        self.fail(f"Duplicate method '{method.name}' in struct '{name.value}'",name)
                    methods.append(method)
                    self.separators()
                    continue
                field=self.expect("IDENT")
                self.expect("COLON")
                field_type=self.parse_type()
                fields.append((field.value,field_type))
                if not self.at("NEWLINE","END"):self.fail("Expected a newline after struct field or method")
                self.separators()
            self.expect("END")
            if not fields and not methods:self.fail("A struct must declare at least one field or method",name)
            return A.Struct(t.line,t.column,name.value,fields,methods,interfaces)
        if self.match("ENUM"):
            name=self.expect("IDENT")
            variants=[]
            self.separators()
            while not self.at("END","EOF"):
                variant=self.expect("IDENT")
                if variant.value in variants:self.fail(f"Duplicate enum variant '{variant.value}'",variant)
                variants.append(variant.value)
                self.match("COMMA")
                if not self.at("NEWLINE","END"):self.fail("Expected a newline after enum variant")
                self.separators()
            self.expect("END")
            if not variants:self.fail("An enum must declare at least one variant",name)
            return A.Enum(t.line,t.column,name.value,variants)
        if self.at("IDENT") and t.value=="type" and self.i+1<len(self.tokens) and self.tokens[self.i+1].kind=="IDENT":
            self.take()
            name=self.expect("IDENT").value
            self.expect("EQUAL")
            target=self.parse_type()
            return A.TypeAlias(t.line,t.column,name,target)
        if self.match("LET","CONSTANT"):
            is_constant=t.kind=="CONSTANT"
            n=self.expect("IDENT");annotation=self.parse_type() if self.match("COLON") else None
            self.expect("EQUAL");value=self.expression()
            return A.Constant(t.line,t.column,n.value,value,annotation) if is_constant else A.Let(t.line,t.column,n.value,value,annotation)
        if self.match("SET"):
            target=self.expression(7)
            if not self.at(*self.ASSIGNMENTS):self.fail("Expected an assignment operator after set")
            op=self.take().kind;return A.Assign(t.line,t.column,target,op,self.expression())
        if self.match("SAY"):return A.Say(t.line,t.column,self.expression())
        if self.match("IF"):
            branches=[(self.expression(),self.block(("OTHERWISE","END")))];other=[]
            while self.match("OTHERWISE"):
                if self.match("IF"):branches.append((self.expression(),self.block(("OTHERWISE","END"))))
                else:other=self.block(("END",));break
            self.expect("END");return A.If(t.line,t.column,branches,other)
        if self.match("FUNCTION"):
            name=self.expect("IDENT");generic_params=[]
            if self.match("LT"):
                while True:
                    parameter=self.expect("IDENT").value
                    if parameter in generic_params:self.fail(f"Duplicate generic parameter '{parameter}'",name)
                    generic_params.append(parameter)
                    if not self.match("COMMA"):break
                self.expect("GT")
            self.expect("LPAREN");params=[];param_types=[];saw_default=False
            if not self.at("RPAREN"):
                while True:
                    p=self.expect("IDENT");ptype=self.parse_type() if self.match("COLON") else None
                    default=self.expression() if self.match("EQUAL") else None
                    if default is not None:saw_default=True
                    elif saw_default:self.fail("Required parameters cannot follow optional parameters",p)
                    params.append((p.value,default));param_types.append(ptype)
                    if not self.match("COMMA"):break
            self.expect("RPAREN")
            return_type=self.parse_type() if self.match("ARROW") else None
            body=self.block(("END",));self.expect("END")
            return A.Function(t.line,t.column,name.value,params,body,param_types,return_type,generic_params)
        if self.match("RETURN"):
            value=None if self.at("NEWLINE","END","EOF") else self.expression();return A.Return(t.line,t.column,value)
        if self.match("REPEAT"):
            count=self.expression();self.expect("TIMES");body=self.block(("END",));self.expect("END");return A.Repeat(t.line,t.column,count,body)
        if self.match("WHILE"):
            cond=self.expression();body=self.block(("END",));self.expect("END");return A.While(t.line,t.column,cond,body)
        if self.match("BREAK"):return A.Break(t.line,t.column)
        if self.match("CONTINUE"):return A.Continue(t.line,t.column)
        expr=self.expression()
        if self.at(*self.ASSIGNMENTS):
            op=self.take().kind
            if not isinstance(expr,(A.Variable,A.Get,A.Index)):self.fail("Invalid assignment target",t)
            return A.Assign(t.line,t.column,expr,op,self.expression())
        return A.ExprStmt(t.line,t.column,expr)
    def expression(self,min_prec=0):
        left=self.prefix()
        while True:
            if self.at("LPAREN"):
                t=self.take();args=[];named_args=[];self.separators()
                if not self.at("RPAREN"):
                    while True:
                        if self.at("IDENT") and self.i+1<len(self.tokens) and self.tokens[self.i+1].kind=="EQUAL":
                            key=self.take().value;self.take();named_args.append((key,self.expression()))
                        else:
                            if named_args:self.fail("Positional arguments cannot follow named arguments")
                            args.append(self.expression())
                        self.separators()
                        if not self.match("COMMA"):break
                        self.separators()
                        if self.at("RPAREN"):break
                self.expect("RPAREN");left=A.Call(t.line,t.column,left,args,named_args);continue
            if self.match("DOT"):
                t=self.tokens[self.i-1];name=self.expect("IDENT");left=A.Get(t.line,t.column,left,name.value);continue
            if self.match("LBRACKET"):
                t=self.tokens[self.i-1];idx=self.expression();self.expect("RBRACKET");left=A.Index(t.line,t.column,left,idx);continue
            op=self.peek().kind;prec=self.PRECEDENCE.get(op,-1)
            if prec<min_prec:break
            tok=self.take();right=self.expression(prec if op=="POWER" else prec+1);left=A.Binary(tok.line,tok.column,left,op,right)
        return left
    def prefix(self):
        t=self.peek()
        if self.match("MINUS","NOT"):
            op=self.tokens[self.i-1];return A.Unary(op.line,op.column,op.kind,self.expression(3 if op.kind=="NOT" else 6))
        if self.match("NUMBER"):return A.Literal(t.line,t.column,t.value)
        if self.match("STRING"):return A.Interpolated(t.line,t.column,t.value) if "{" in t.value else A.Literal(t.line,t.column,t.value)
        if self.match("TRUE","FALSE","NIL"):return A.Literal(t.line,t.column,t.value)
        if self.match("IDENT"):return A.Variable(t.line,t.column,t.value)
        if self.match("LPAREN"):
            e=self.expression();self.expect("RPAREN");return e
        if self.match("LBRACKET"):
            items=[];self.separators()
            if not self.at("RBRACKET"):
                items.append(self.expression());self.separators()
                while self.match("COMMA"):
                    self.separators()
                    if self.at("RBRACKET"):break
                    items.append(self.expression());self.separators()
            self.expect("RBRACKET");return A.ListLiteral(t.line,t.column,items)
        if self.match("LBRACE"):
            entries=[];self.separators()
            if not self.at("RBRACE"):
                while True:
                    key=self.match("IDENT","STRING")
                    if not key:self.fail("Object keys must be names or strings")
                    self.expect("COLON");entries.append((str(key.value),self.expression()));self.separators()
                    if not self.match("COMMA"):break
                    self.separators()
                    if self.at("RBRACE"):break
            self.expect("RBRACE");return A.ObjectLiteral(t.line,t.column,entries)
        self.fail("Expected an expression",t)
def parse(tokens,source="",filename="<source>"):return Parser(tokens,source,filename).parse()
