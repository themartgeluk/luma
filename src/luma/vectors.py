from __future__ import annotations
import json, math, sqlite3, uuid
from pathlib import Path
from .runtime import BoundMethod, NativeFunction
class VectorStore:
    def __init__(self,path):
        self.path=Path(path).resolve();self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(self.path))
        self.db.execute("CREATE TABLE IF NOT EXISTS vectors (id TEXT PRIMARY KEY, text TEXT NOT NULL, vector TEXT NOT NULL, metadata TEXT NOT NULL)");self.db.commit()
    def add(self,text,vector,metadata=None,identifier=None):
        if not isinstance(text,str) or not text:raise ValueError("Vector text must be non-empty")
        v=[float(x) for x in vector]
        if not v or any(not math.isfinite(x) for x in v):raise ValueError("Vector must contain finite numeric values")
        identifier=str(identifier or uuid.uuid4())
        self.db.execute("INSERT OR REPLACE INTO vectors VALUES (?,?,?,?)",(identifier,text,json.dumps(v),json.dumps(metadata or {})));self.db.commit();return identifier
    def remove(self,identifier):
        cur=self.db.execute("DELETE FROM vectors WHERE id=?",(str(identifier),));self.db.commit();return cur.rowcount>0
    def search(self,vector,limit=5):
        query=[float(x) for x in vector]
        if not query or not 1<=int(limit)<=100:raise ValueError("search requires a vector and limit from 1 to 100")
        results=[]
        for ident,text,raw,meta in self.db.execute("SELECT id,text,vector,metadata FROM vectors"):
            candidate=json.loads(raw)
            if len(candidate)!=len(query):continue
            dot=sum(a*b for a,b in zip(query,candidate));na=sum(a*a for a in query)**0.5;nb=sum(b*b for b in candidate)**0.5
            score=dot/(na*nb) if na and nb else 0.0
            results.append({"id":ident,"text":text,"score":score,"metadata":json.loads(meta)})
        return sorted(results,key=lambda r:r["score"],reverse=True)[:int(limit)]
    def close(self):self.db.close()
    def luma_property(self,name):
        methods={"add":(lambda s,t,v,m=None,i=None:s.add(t,v,m,i),2,4),"remove":(lambda s,i:s.remove(i),1,1),"search":(lambda s,v,l=5:s.search(v,l),1,2),"close":(lambda s:s.close(),0,0)}
        if name in methods:
            fn,lo,hi=methods[name];return BoundMethod(name,self,fn,lo,hi)
        raise AttributeError(name)
def build_vectors(root):
    base=Path(root).resolve()
    def open_store(path):
        p=(base/str(path)).resolve()
        try:p.relative_to(base)
        except ValueError:raise PermissionError("Vector database path escapes project directory")
        return VectorStore(p)
    return {"open":NativeFunction("vectors.open",open_store,1,1)}
