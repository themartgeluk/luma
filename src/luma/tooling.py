from __future__ import annotations
import argparse, dataclasses, json, os, re, sys, threading, traceback, unittest
from pathlib import Path
from .lexer import lex
from .parser import parse
from . import ast_nodes as A
from .errors import LumaError
from .cli import compile_source
from .type_checker import check_program

KEYWORDS = sorted({"let","set","constant","say","if","otherwise","end","function","return","repeat","times","while","break","continue","true","false","nil","and","or","not","import","from","as","export","struct","enum","match","case","interface","implements","try","catch","finally","throw"})
BUILTINS = {"say":"Write a value to standard output.","input":"Read a line of input.","length":"Return the length of a string, list, or object.","type":"Return the LUMA type name.","number":"Convert a value to a number.","text":"Convert a value to text.","random":"Generate a random number.","range":"Create a list of integers.","clock":"Return the current Unix timestamp."}

def nodes(value):
    if dataclasses.is_dataclass(value):
        yield value
        for f in dataclasses.fields(value):
            if f.name in ("line","column"): continue
            yield from nodes(getattr(value,f.name))
    elif isinstance(value,(list,tuple)):
        for item in value: yield from nodes(item)
    elif isinstance(value,dict):
        for item in value.values(): yield from nodes(item)

def parse_safe(source, filename="<source>"):
    return parse(lex(source,filename),source,filename)

def _code_comment(line):
    if line.lstrip().startswith("///"):return "",line
    quote=None; triple=False; escaped=False
    for i,ch in enumerate(line):
        if quote:
            if escaped: escaped=False
            elif ch=="\\": escaped=True
            elif triple and line.startswith(quote*3,i): return line[:i],line[i:]
            elif not triple and ch==quote: quote=None
        elif ch=="'" or ch=='"':
            quote=ch; triple=line.startswith(ch*3,i)
        elif ch=="#": return line[:i],line[i:]
    return line,""

def _space_code(code):
    out=[]; i=0; quote=None; triple=False; escaped=False
    operators=("**=","**","+=","-=","*=","/=","==","!=","<=",">=","=","+","-","*","/","<",">")
    while i<len(code):
        ch=code[i]
        if quote:
            out.append(ch)
            if escaped:
                escaped=False
            elif ch == "\\":
                escaped=True
            elif triple and code.startswith(quote*3,i):
                out.extend([quote,quote]); i+=2; quote=None; triple=False
            elif not triple and ch==quote:
                quote=None
            i+=1
            continue
        if ch == "'" or ch == '"':
            quote=ch; triple=code.startswith(ch*3,i); out.append(ch)
            if triple:
                out.extend([ch,ch]); i+=3
            else:
                i+=1
            continue
        if ch in "+-" and (i==0 or code[i-1] in "([{,:="):
            out.append(ch); i+=1; continue
        op=next((x for x in operators if code.startswith(x,i)),None)
        if op:
            while out and out[-1]==" ":out.pop()
            out.append(" "+op+" "); i+=len(op)
            while i<len(code) and code[i]==" ":i+=1
            continue
        if ch==",":
            while out and out[-1]==" ":out.pop()
            out.append(", "); i+=1
            while i<len(code) and code[i]==" ":i+=1
            continue
        out.append(ch); i+=1
    return "".join(out).strip()

def format_source(source, indent=4):
    for delimiter in ('"""', "'''"):
        positions=[m.start() for m in re.finditer(re.escape(delimiter),source)]
        for start,end in zip(positions[::2],positions[1::2]):
            if "\n" in source[start:end]:return source
    lines=source.splitlines()
    depth=0;out=[]
    for raw in lines:
        stripped=raw.strip()
        if not stripped:
            if out and out[-1]!="":out.append("")
            continue
        code,comment=_code_comment(stripped)
        first=(code.strip().split(" ",1)[0] if code.strip() else "#")
        if first=="end":depth=max(0,depth-1)
        elif first=="otherwise":depth=max(0,depth-1)
        formatted=_space_code(code.strip())
        is_doc=comment.startswith("///")
        if is_doc and depth==0 and out and out[-1]!="" and not out[-1].lstrip().startswith("///"):out.append("")
        if depth==0 and first in ("function","if","while","repeat") and out and out[-1]!="" and not out[-1].lstrip().startswith("///"):out.append("")
        line=(" "*(depth*indent))+formatted
        if comment:line+=(" " if formatted else "")+comment.strip()
        out.append(line)
        if first in ("function","if","while","repeat","otherwise"):depth+=1
    return "\n".join(out).rstrip()+"\n"

def discover_files(paths):
    found=[]
    for raw in paths or ["."]:
        p=Path(raw)
        if p.is_file() and p.suffix==".luma": found.append(p)
        elif p.is_dir(): found.extend(x for x in p.rglob("*.luma") if ".luma" not in x.parts and "dist" not in x.parts and "build" not in x.parts)
    return sorted(set(x.resolve() for x in found))

def lint_source(source, filename="<source>", config=None):
    config=config or {}; rules=config.get("rules",{})
    diagnostics=[]
    ignored={}
    for index,line in enumerate(source.splitlines(),1):
        match=re.search(r"#\s*luma:\s*ignore(?:\s+([A-Za-z0-9_-]+))?",line)
        if match:
            rule=match.group(1) or "*"
            target=index if line[:line.find("#")].strip() else index+1
            ignored.setdefault(target,set()).add(rule)
    def add(rule,message,node,severity="warning"):
        if rule in ignored.get(getattr(node,"line",1),set()) or "*" in ignored.get(getattr(node,"line",1),set()):return
        setting=rules.get(rule,{})
        if setting=="off" or (isinstance(setting,dict) and setting.get("severity")=="off"):return
        level=setting.get("severity",severity) if isinstance(setting,dict) else severity
        diagnostics.append({"rule":rule,"message":message,"severity":level,"line":getattr(node,"line",1),"column":getattr(node,"column",1)})
    try: tree=parse_safe(source,filename)
    except LumaError as exc:
        return [{"rule":"syntax","message":exc.message,"severity":"error","line":exc.line,"column":exc.column}]
    declarations={}
    uses=[]
    imports=[]
    for n in nodes(tree):
        if isinstance(n,(A.Let,A.Constant,A.Function)):
            declarations.setdefault(n.name,[]).append(n)
        elif isinstance(n,A.Import): imports.append((n.alias,n))
        elif isinstance(n,A.FromImport): imports.extend((alias,n) for _,alias in n.names)
        elif isinstance(n,A.Variable): uses.append(n)
        elif isinstance(n,A.Binary) and n.op in ("EQ","NE") and isinstance(n.left,A.Literal) and isinstance(n.right,A.Literal) and type(n.left.value)!=type(n.right.value):
            add("suspicious-comparison","Comparing values with different literal types is usually unintended.",n)
    for name,decls in declarations.items():
        if not any(u.name==name and u.line>=decls[0].line for u in uses):
            add("unused-variable",f"'{name}' is declared but never used.",decls[0])
    for name,node in imports:
        if not any(u.name==name for u in uses):add("unused-import",f"Imported name '{name}' is never used.",node)
    def unreachable(body):
        terminal=False
        for stmt in body:
            if terminal:add("unreachable-code","This statement cannot be reached.",stmt)
            if isinstance(stmt,(A.Return,A.Break,A.Continue)):terminal=True
            if isinstance(stmt,A.If) and stmt.otherwise and stmt.branches and all(unreachable_nested(b) for _,b in stmt.branches) and unreachable_nested(stmt.otherwise):terminal=True
    def unreachable_nested(body):
        return bool(body and isinstance(body[-1],(A.Return,A.Break,A.Continue)))
    for n in nodes(tree):
        if isinstance(n,A.Function):unreachable(n.body)
        elif isinstance(n,(A.If,A.While,A.Repeat)):
            if isinstance(n,A.If):
                for _,b in n.branches:unreachable(b)
                unreachable(n.otherwise)
            else:unreachable(n.body)
    # Basic static checks that are safe without inventing a type system.
    for n in nodes(tree):
        if isinstance(n,A.Binary) and n.op in ("PLUS","MINUS","STAR","SLASH","PERCENT","POWER"):
            if isinstance(n.left,A.Literal) and isinstance(n.right,A.Literal):
                a,b=n.left.value,n.right.value
                if isinstance(a,str) != isinstance(b,str) and n.op=="PLUS":
                    add("possible-type-error","'+' combines incompatible literal types.",n,"error")
                if n.op in ("SLASH","PERCENT") and b==0:add("division-by-zero","This expression divides by zero.",n,"error")
    return diagnostics

def _line_index(source):
    return [0]+[m.end() for m in re.finditer("\\n",source)]
def _position(source,offset):
    starts=_line_index(source); line=max(0,__import__("bisect").bisect_right(starts,offset)-1)
    return {"line":line,"character":offset-starts[line]}
def _offset(source,line,char):
    starts=_line_index(source)
    if line<0 or line>=len(starts):return len(source)
    return min(len(source),starts[line]+char)

def symbols(source):
    tree=parse_safe(source)
    result=[];lines=source.splitlines()
    for n in nodes(tree):
        if isinstance(n,(A.Function,A.Let,A.Constant)):
            name=n.name;line=max(0,n.line-1);text=lines[line] if line<len(lines) else ""
            col=max(0,text.find(name))
            result.append({"name":name,"kind":12 if isinstance(n,A.Function) else 13,"line":line,"column":col,"node":n})
    return result

def _doc_for(source,line):
    lines=source.splitlines(); i=line-2; docs=[]
    while i>=0 and lines[i].lstrip().startswith("///"):
        docs.insert(0,lines[i].lstrip()[3:].strip());i-=1
    return "\n".join(docs)

class LanguageServer:
    def __init__(self):
        self.documents={};self.shutdown=False;self.root=Path.cwd()
    def analyze(self,uri):
        source=self.documents.get(uri,"")
        try:
            tree=parse_safe(source,uri)
            diagnostics=lint_source(source,uri)
            try:
                check_program(tree,filename=uri,source=source)
            except LumaError as exc:
                diagnostics.append({"rule":"type","message":exc.message,"severity":"error","line":exc.line,"column":exc.column})
            return tree,diagnostics
        except LumaError as exc:return None,[{"rule":"syntax","message":exc.message,"severity":"error","line":exc.line,"column":exc.column}]
    def publish(self,uri,write):
        _,items=self.analyze(uri)
        diags=[{"range":{"start":{"line":max(0,d["line"]-1),"character":max(0,d["column"]-1)},"end":{"line":max(0,d["line"]-1),"character":max(0,d["column"])}},
                "severity":1 if d["severity"]=="error" else 2,"source":"luma","code":d["rule"],"message":d["message"]} for d in items]
        write({"jsonrpc":"2.0","method":"textDocument/publishDiagnostics","params":{"uri":uri,"diagnostics":diags}})
    def request(self,method,p,write):
        uri=p.get("textDocument",{}).get("uri","")
        source=self.documents.get(uri,"")
        if method=="initialize":
            root=p.get("rootUri")
            if root and root.startswith("file://"):self.root=Path(__import__("urllib.parse").parse.unquote(root[7:]))
            return {"capabilities":{"textDocumentSync":{"openClose":True,"change":2},"completionProvider":{"triggerCharacters":[".","("]},"hoverProvider":True,"definitionProvider":True,"referencesProvider":True,"renameProvider":True,"documentSymbolProvider":True,"workspaceSymbolProvider":True,"signatureHelpProvider":{"triggerCharacters":["(",","]},"codeActionProvider":True,"documentFormattingProvider":True},"serverInfo":{"name":"LUMA Language Server","version":"0.6.0"}}
        if method=="textDocument/didOpen":
            self.documents[uri]=p["textDocument"]["text"];self.publish(uri,write);return None
        if method=="textDocument/didChange":
            changes=p.get("contentChanges",[])
            for c in changes:
                if "range" not in c:source=c["text"]
                else:
                    r=c["range"];a=_offset(source,r["start"]["line"],r["start"]["character"]);b=_offset(source,r["end"]["line"],r["end"]["character"]);source=source[:a]+c["text"]+source[b:]
            if changes:self.documents[uri]=source
            self.publish(uri,write);return None
        if method=="textDocument/didClose":
            self.documents.pop(uri,None);write({"jsonrpc":"2.0","method":"textDocument/publishDiagnostics","params":{"uri":uri,"diagnostics":[]}});return None
        if method=="textDocument/formatting":
            return [{"range":{"start":{"line":0,"character":0},"end":{"line":10**6,"character":0}},"newText":format_source(source)}]
        if method=="textDocument/completion":
            items=[{"label":k,"kind":14,"detail":"LUMA keyword"} for k in KEYWORDS]
            items += [{"label":k,"kind":3,"detail":"LUMA built-in","documentation":v} for k,v in BUILTINS.items()]
            try:
                for s in symbols(source):items.append({"label":s["name"],"kind":s["kind"],"detail":"Project symbol","documentation":_doc_for(source,s["line"]+1)})
            except LumaError:pass
            return {"isIncomplete":False,"items":items}
        if method=="textDocument/hover":
            pos=p.get("position",{});name=self.word_at(source,pos)
            if not name:return None
            if name in BUILTINS:return {"contents":{"kind":"markdown","value":"**"+name+"** — "+BUILTINS[name]}}
            try:
                sym=next((x for x in symbols(source) if x["name"]==name),None)
                if sym:return {"contents":{"kind":"markdown","value":"**"+name+"**\n\n"+(_doc_for(source,sym["line"]+1) or "LUMA project symbol.")}}
            except LumaError:pass
            return None
        if method=="textDocument/definition":
            name=self.word_at(source,p.get("position",{}))
            try:
                sym=next((x for x in symbols(source) if x["name"]==name),None)
                if sym:return {"uri":uri,"range":{"start":{"line":sym["line"],"character":sym["column"]},"end":{"line":sym["line"],"character":sym["column"]+len(name)}}}
            except LumaError:pass
            return None
        if method=="textDocument/references" or method=="textDocument/rename":
            name=self.word_at(source,p.get("position",{}))
            if not name:return [] if method.endswith("references") else {"changes":{}}
            edits=[]
            try:
                for token in lex(source,uri):
                    if token.kind=="IDENT" and token.value==name:
                        a={"line":token.line-1,"character":token.column-1}
                        b={"line":token.line-1,"character":token.column-1+len(name)}
                        edits.append({"range":{"start":a,"end":b},"newText":p.get("newName",name)})
            except LumaError:pass
            if method.endswith("rename"):return {"changes":{uri:edits}}
            return [{"uri":uri,"range":e["range"]} for e in edits]
        if method=="textDocument/documentSymbol":
            try:return [{"name":s["name"],"kind":s["kind"],"range":{"start":{"line":s["line"],"character":s["column"]},"end":{"line":s["line"],"character":s["column"]+len(s["name"])}}, "selectionRange":{"start":{"line":s["line"],"character":s["column"]},"end":{"line":s["line"],"character":s["column"]+len(s["name"])}}} for s in symbols(source)]
            except LumaError:return []
        if method=="workspace/symbol":
            out=[]
            for u,src in self.documents.items():
                try:
                    for s in symbols(src):
                        if p.get("query","").lower() in s["name"].lower():out.append({"name":s["name"],"kind":s["kind"],"location":{"uri":u,"range":{"start":{"line":s["line"],"character":s["column"]},"end":{"line":s["line"],"character":s["column"]+len(s["name"])}}}})
                except LumaError:pass
            return out
        if method=="textDocument/signatureHelp":
            name=self.word_at(source,p.get("position",{}))
            try:
                tree=parse_safe(source,uri)
                fn=next((n for n in nodes(tree) if isinstance(n,A.Function) and n.name==name),None)
                if fn:return {"signatures":[{"label":name+"("+", ".join(n+(("=" + "?") if d is not None else "") for n,d in fn.params)+")","documentation":_doc_for(source,fn.line),"parameters":[{"label":n} for n,d in fn.params]}],"activeSignature":0,"activeParameter":0}
            except LumaError:pass
            return {"signatures":[]}
        if method=="textDocument/codeAction":
            actions=[]
            for diagnostic in p.get("context",{}).get("diagnostics",[]):
                rule=diagnostic.get("code")
                if not rule or rule=="syntax":continue
                line=diagnostic.get("range",{}).get("start",{}).get("line",0)
                position={"line":line,"character":0}
                actions.append({"title":f"Suppress {rule} on this line","kind":"quickfix","diagnostics":[diagnostic],"edit":{"changes":{uri:[{"range":{"start":position,"end":position},"newText":f"# luma: ignore {rule}\n"}]}}})
            return actions
        return None
    @staticmethod
    def word_at(source,pos):
        lines=source.splitlines();line=pos.get("line",0)
        if line>=len(lines):return ""
        text=lines[line];col=pos.get("character",0)
        for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*",text):
            if m.start()<=col<=m.end():return m.group()
        return ""
    def serve(self,inp=None,out=None):
        inp=inp or sys.stdin.buffer;out=out or sys.stdout.buffer
        def write(obj):
            data=json.dumps(obj,separators=(",",":")).encode()
            out.write(b"Content-Length: "+str(len(data)).encode()+b"\r\n\r\n"+data);out.flush()
        while True:
            headers={}
            while True:
                line=inp.readline()
                if not line:return
                if line in (b"\r\n",b"\n"):break
                if b":" in line:
                    k,v=line.decode("ascii","replace").split(":",1);headers[k.lower()]=v.strip()
            try:msg=json.loads(inp.read(int(headers.get("content-length","0"))))
            except Exception:continue
            method=msg.get("method");ident=msg.get("id")
            try:
                if method=="exit":return
                result=self.request(method,msg.get("params",{}),write) if method else None
                if method=="shutdown":self.shutdown=True
                if ident is not None:write({"jsonrpc":"2.0","id":ident,"result":result})
            except Exception as exc:
                if ident is not None:write({"jsonrpc":"2.0","id":ident,"error":{"code":-32603,"message":str(exc)}})
def lsp_main(argv=None):
    LanguageServer().serve();return 0

def lint_main(argv=None):
    ap=argparse.ArgumentParser(prog="luma lint");ap.add_argument("paths",nargs="*");ap.add_argument("--format",choices=("text","json"),default="text");ap.add_argument("--config",default="luma.toml");args=ap.parse_args(argv)
    config={}
    try:
        try:import tomllib
        except ImportError:import tomli as tomllib
        p=Path(args.config)
        if p.is_file():config=tomllib.loads(p.read_text()).get("lint",{})
    except Exception as exc:print(f"luma lint: config error: {exc}",file=sys.stderr);return 2
    all_items=[];failed=False
    for path in discover_files(args.paths):
        try:items=lint_source(path.read_text(encoding="utf-8"),str(path),config)
        except OSError as exc:print(exc,file=sys.stderr);failed=True;continue
        for d in items:
            d["file"]=str(path);all_items.append(d);failed|=d["severity"]=="error"
            if args.format=="text":print(f'{path}:{d["line"]}:{d["column"]}: {d["severity"]}: {d["message"]} [{d["rule"]}]')
    if args.format=="json":print(json.dumps(all_items,indent=2))
    if not all_items:print("LUMA lint: no issues found.")
    return 1 if failed else 0

def fmt_main(argv=None):
    ap=argparse.ArgumentParser(prog="luma fmt");ap.add_argument("paths",nargs="*");ap.add_argument("--check",action="store_true");ap.add_argument("--write",action="store_true");ap.add_argument("--indent",type=int);args=ap.parse_args(argv)
    indent=args.indent
    if indent is None:
        try:
            import tomllib
        except ImportError:
            import tomli as tomllib
        config=Path("luma.toml")
        try:indent=int(tomllib.loads(config.read_text(encoding="utf-8")).get("format",{}).get("indent",4)) if config.is_file() else 4
        except (OSError,ValueError,TypeError):indent=4
    if indent<1 or indent>8:print("luma fmt: indent must be between 1 and 8",file=sys.stderr);return 2
    files=discover_files(args.paths)
    if not files:print("luma fmt: no .luma files found.");return 0
    changed=[]
    for p in files:
        try:old=p.read_text(encoding="utf-8");new=format_source(old,indent)
        except (OSError,LumaError) as exc:print(f"{p}: {exc}",file=sys.stderr);return 2
        if old!=new:
            changed.append(p)
            if args.write or not args.check:p.write_text(new,encoding="utf-8")
    if args.check:
        for p in changed:print(f"Would reformat {p}")
        return 1 if changed else 0
    print(f"LUMA fmt: formatted {len(changed)} file(s).")
    return 0

def docs_main(argv=None):
    ap=argparse.ArgumentParser(prog="luma docs");ap.add_argument("path",nargs="?",default=".");ap.add_argument("--output",default="docs/api");args=ap.parse_args(argv)
    root=Path(args.path).resolve();files=discover_files([str(root)]);items=[]
    for p in files:
        source=p.read_text(encoding="utf-8")
        try:tree=parse_safe(source,str(p))
        except LumaError:continue
        for n in nodes(tree):
            if isinstance(n,A.Function):items.append((str(p.relative_to(root) if root.is_dir() else p),n.name,[(a,b is not None) for a,b in n.params],_doc_for(source,n.line)))
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    esc=lambda s:__import__("html").escape(str(s))
    rows="".join(f"<article><h2>{esc(name)}</h2><p><code>{esc(name)}({', '.join(a+('=' if optional else '') for a,optional in params)})</code></p><p>{esc(doc or 'No documentation comment provided.')}</p><small>{esc(file)}</small></article>" for file,name,params,doc in items)
    (out/"index.html").write_text("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>LUMA API Documentation</title><style>body{font:16px system-ui;max-width:900px;margin:3rem auto;padding:0 1rem;color:#222}article{padding:1rem 0;border-bottom:1px solid #ddd}code{background:#eee;padding:.2rem .4rem}small{color:#666}</style></head><body><h1>LUMA API Documentation</h1>"+(rows or "<p>No documented functions found.</p>")+"</body></html>",encoding="utf-8")
    print(f"Generated {out/'index.html'} ({len(items)} function(s)).");return 0

def _debug_interactive(path):
    from .interpreter import Interpreter
    source=path.read_text(encoding="utf-8");program=compile_source(source,str(path))
    breaks=set();mode={"kind":"step","depth":0};current=[None]
    def trace(node,interp):
        current[0]=node
        hit=node.line in breaks
        current_depth=interp.function_depth
        step=(mode["kind"]=="step" or (mode["kind"]=="next" and current_depth<=mode["depth"]) or (mode["kind"]=="out" and current_depth<mode["depth"]))
        if hit or step:
            print(f"\nPaused at {path}:{node.line}. Commands: continue, step, next, out, break N, vars, stack, quit")
            while True:
                try:cmd=input("(luma-debug) ").strip().split()
                except EOFError:cmd=["continue"]
                if not cmd:continue
                if cmd[0] in ("continue","c"):mode["kind"]="continue";break
                if cmd[0] in ("step","s"):mode["kind"]="step";mode["depth"]=interp.function_depth;break
                if cmd[0] in ("next","n"):mode["kind"]="next";mode["depth"]=interp.function_depth;break
                if cmd[0] in ("out","o"):mode["kind"]="out";mode["depth"]=interp.function_depth;break
                if cmd[0]=="break" and len(cmd)>1:breaks.add(int(cmd[1]));print("Breakpoint added.");continue
                if cmd[0] in ("vars","v"):
                    scope=interp.env;values={}
                    while scope:
                        values.update({k:b.value for k,b in scope.values.items()});scope=scope.parent
                    print(values);continue
                if cmd[0]=="stack":print("Current function depth:",interp.function_depth);continue
                if cmd[0]=="quit":raise KeyboardInterrupt
            if mode["kind"]=="continue":return
    vm=Interpreter(source=source,filename=str(path),trace_hook=trace)
    print("LUMA debugger. Execution starts paused at the first statement.")
    try:vm.run(program)
    except KeyboardInterrupt:print("Debugging stopped.")
    except LumaError as exc:print(exc,file=sys.stderr);return 1
    return 0

def debug_main(argv=None):
    ap=argparse.ArgumentParser(prog="luma debug");ap.add_argument("file");args=ap.parse_args(argv);return _debug_interactive(Path(args.file))

def main(argv=None):
    ap=argparse.ArgumentParser(prog="luma tooling");ap.add_argument("command",choices=("fmt","lint","lsp","docs","debug"));args,rest=ap.parse_known_args(argv)
    return {"fmt":fmt_main,"lint":lint_main,"lsp":lsp_main,"docs":docs_main,"debug":debug_main}[args.command](rest)
