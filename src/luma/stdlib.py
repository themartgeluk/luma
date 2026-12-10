from __future__ import annotations
import math, json, os, platform, random, sys
from pathlib import Path
from datetime import datetime, date, time, timedelta, timezone
from .runtime import NativeFunction
from . import __version__

def build_std(interpreter, project_root):
    root=Path(project_root).resolve()
    rng=random.Random()
    def fn(name, func, lo, hi=None): return NativeFunction(name,func,lo,hi)
    def safe_path(value):
        if not isinstance(value,str) or not value: raise ValueError("Path must be a non-empty string")
        p=(root/value).resolve()
        try:p.relative_to(root)
        except ValueError:raise PermissionError("Path escapes the project directory")
        return p
    def read(path):
        p=safe_path(path)
        if not p.is_file(): raise FileNotFoundError(f"File not found: {path}")
        return p.read_text(encoding="utf-8")
    def write(path,data):
        p=safe_path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(str(data),encoding="utf-8");return None
    def append(path,data):
        p=safe_path(path);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("a",encoding="utf-8") as f:f.write(str(data))
        return None
    files={
      "read":fn("files.read",read,1,1),"write":fn("files.write",write,2,2),"append":fn("files.append",append,2,2),
      "exists":fn("files.exists",lambda p:safe_path(p).exists(),1,1),
      "delete":fn("files.delete",lambda p:(safe_path(p).unlink() if safe_path(p).is_file() else (_ for _ in ()).throw(FileNotFoundError(str(p)))),1,1),
      "mkdir":fn("files.mkdir",lambda p:(safe_path(p).mkdir(parents=True,exist_ok=True),None)[1],1,1),
      "list":fn("files.list",lambda p:sorted(x.name for x in safe_path(p).iterdir()),1,1)
    }
    mathmod={k:fn("math."+k,v,lo,hi) for k,v,lo,hi in [
      ("abs",abs,1,1),("round",round,1,2),("floor",math.floor,1,1),("ceil",math.ceil,1,1),("sqrt",math.sqrt,1,1),
      ("power",pow,2,2),("min",min,1,None),("max",max,1,None),("clamp",lambda x,a,b:max(a,min(b,x)),3,3),
      ("sin",math.sin,1,1),("cos",math.cos,1,1),("tan",math.tan,1,1),("log",math.log,1,2)]}
    mathmod.update({"PI":math.pi,"E":math.e})
    strings={k:fn("strings."+k,v,lo,hi) for k,v,lo,hi in [
      ("uppercase",lambda s:s.upper(),1,1),("lowercase",lambda s:s.lower(),1,1),("trim",lambda s:s.strip(),1,1),
      ("split",lambda s,sep=None:s.split(sep),1,2),("join",lambda sep,items:sep.join(str(x) for x in items),2,2),
      ("replace",lambda s,a,b:s.replace(a,b),3,3),("contains",lambda s,x:x in s,2,2),
      ("starts_with",lambda s,x:s.startswith(x),2,2),("ends_with",lambda s,x:s.endswith(x),2,2),
      ("substring",lambda s,start,end=None:s[start:end],2,3)]}
    jsonmod={"stringify":fn("json.stringify",lambda x:json.dumps(x,ensure_ascii=False,separators=(",",":")),1,1),
             "parse":fn("json.parse",lambda s:json.loads(s),1,1)}
    dates={
      "now":fn("dates.now",lambda:datetime.now().astimezone().isoformat(),0,0),
      "today":fn("dates.today",lambda:date.today().isoformat(),0,0),
      "timestamp":fn("dates.timestamp",lambda:datetime.now(timezone.utc).timestamp(),0,0),
      "format":fn("dates.format",lambda stamp,pattern="%Y-%m-%d %H:%M:%S":datetime.fromtimestamp(float(stamp)).strftime(pattern),1,2),
      "parse":fn("dates.parse",lambda value,pattern="%Y-%m-%d":datetime.strptime(value,pattern).timestamp(),1,2),
      "add_days":fn("dates.add_days",lambda value,days:(datetime.fromisoformat(value)+timedelta(days=days)).isoformat(),2,2)}
    randommod={
      "seed":fn("random.seed",lambda n:(rng.seed(n),None)[1],1,1),
      "number":fn("random.number",lambda:rng.random(),0,0),
      "integer":fn("random.integer",lambda a,b:rng.randint(a,b),2,2),
      "choice":fn("random.choice",lambda xs:rng.choice(xs),1,1),
      "shuffle":fn("random.shuffle",lambda xs:(lambda y:(rng.shuffle(y),y)[1])(list(xs)),1,1)}
    system={
      "cwd":fn("system.cwd",lambda:str(root),0,0),
      "os":platform.system(),"platform":platform.platform(),"version":__version__,
      "args":list(sys.argv[1:]),
      "env":fn("system.env",lambda key,default=None:os.environ.get(key,default),1,2)}
    def invoke(fnvalue,args):
        if hasattr(fnvalue,"call"):return fnvalue.call(args)
        return interpreter.invoke_luma(fnvalue,args)
    collections={
      "map":fn("collections.map",lambda xs,f:[invoke(f,[x]) for x in xs],2,2),
      "filter":fn("collections.filter",lambda xs,f:[x for x in xs if interpreter.truthy(invoke(f,[x]))],2,2),
      "reduce":fn("collections.reduce",lambda xs,f,initial:__import__("functools").reduce(lambda a,b:invoke(f,[a,b]),xs,initial),3,3),
      "sort":fn("collections.sort",lambda xs:sorted(xs),1,1),
      "reverse":fn("collections.reverse",lambda xs:list(reversed(xs)),1,1),
      "find":fn("collections.find",lambda xs,f:next((x for x in xs if interpreter.truthy(invoke(f,[x]))),None),2,2),
      "any":fn("collections.any",lambda xs,f:any(interpreter.truthy(invoke(f,[x])) for x in xs),2,2),
      "all":fn("collections.all",lambda xs,f:all(interpreter.truthy(invoke(f,[x])) for x in xs),2,2),
      "contains":fn("collections.contains",lambda xs,x:x in xs,2,2)}
    from .ai import build_ai
    from .data import build_data
    from .ml import build_ml
    from .vectors import build_vectors
    return {"std.math":mathmod,"std.strings":strings,"std.lists":collections,"std.collections":collections,
            "std.json":jsonmod,"std.files":files,"std.dates":dates,"std.random":randommod,"std.system":system,
            "std.ai":build_ai(interpreter,root),"std.data":build_data(interpreter,root),
            "std.ml":build_ml(interpreter,root),"std.vectors":build_vectors(root)}
