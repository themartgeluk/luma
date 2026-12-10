from __future__ import annotations
import json, math, random
from pathlib import Path
from .runtime import NativeFunction, BoundMethod

def _rows(data):
    if hasattr(data,"rows"):return data.rows
    if isinstance(data,list):return data
    raise ValueError("Expected a list of row objects or a data table")
def _features(rows,names):
    if not rows:raise ValueError("Training data is empty")
    return [[float(r[n]) for n in names] for r in rows]
def _solve(a,b):
    n=len(b);m=[list(map(float,row))+[float(v)] for row,v in zip(a,b)]
    for i in range(n):
        pivot=max(range(i,n),key=lambda r:abs(m[r][i]))
        if abs(m[pivot][i])<1e-12:raise ValueError("Training data is singular; add more varied samples")
        m[i],m[pivot]=m[pivot],m[i];d=m[i][i];m[i]=[x/d for x in m[i]]
        for j in range(n):
            if j!=i:
                f=m[j][i];m[j]=[x-f*y for x,y in zip(m[j],m[i])]
    return [m[i][-1] for i in range(n)]
def _tree(x,y,depth):
    if len(set(y))==1 or depth<=0 or len(x)<4:return {"value":max(set(y),key=y.count)}
    best=None
    for j in range(len(x[0])):
        vals=sorted(set(r[j] for r in x))
        for t in [(a+b)/2 for a,b in zip(vals,vals[1:])]:
            li=[i for i,r in enumerate(x) if r[j]<t];ri=[i for i,r in enumerate(x) if r[j]>=t]
            if not li or not ri:continue
            groups=([y[i] for i in li],[y[i] for i in ri])
            score=sum(len(g)*(1-sum(g.count(c)**2 for c in set(g))/len(g)**2) for g in groups)
            if best is None or score<best[0]:best=(score,j,t,li,ri)
    if best is None:return {"value":max(set(y),key=y.count)}
    _,j,t,li,ri=best
    return {"feature":j,"threshold":t,"left":_tree([x[i] for i in li],[y[i] for i in li],depth-1),"right":_tree([x[i] for i in ri],[y[i] for i in ri],depth-1)}
def _tree_predict(node,row):
    while "value" not in node:node=node["left"] if row[node["feature"]]<node["threshold"] else node["right"]
    return node["value"]
class Model:
    def __init__(self,kind,config,root):
        self.kind=kind;self.config=config or {};self.root=Path(root).resolve();self.features=list(self.config.get("features",[]));self.target=self.config.get("target","label");self.state={}
    def train(self,data):
        rows=_rows(data)
        if not self.features:
            if not rows:raise ValueError("Training data is empty")
            self.features=[k for k in rows[0] if k!=self.target]
        x=_features(rows,self.features);y=[r[self.target] for r in rows] if self.kind!="kmeans" else []
        if self.kind=="linear":
            n=len(self.features)+1;xtx=[[0.0]*n for _ in range(n)];xty=[0.0]*n
            for row,target in zip(x,y):
                v=[1.0]+row
                for i in range(n):
                    xty[i]+=v[i]*float(target)
                    for j in range(n):xtx[i][j]+=v[i]*v[j]
            self.state={"weights":_solve(xtx,xty)}
        elif self.kind in ("logistic","neural"):
            rate=float(self.config.get("learning_rate",0.1));epochs=int(self.config.get("epochs",500))
            if not 0<rate<=1 or not 1<=epochs<=100000:raise ValueError("Invalid training settings")
            if self.kind=="logistic":
                w=[0.0]*(len(self.features)+1)
                for _ in range(epochs):
                    grad=[0.0]*len(w)
                    for row,target in zip(x,y):
                        z=w[0]+sum(a*b for a,b in zip(w[1:],row));p=1/(1+math.exp(-max(-35,min(35,z))));err=p-float(target)
                        grad[0]+=err
                        for j,v in enumerate(row):grad[j+1]+=err*v
                    w=[v-rate*g/len(x) for v,g in zip(w,grad)]
                self.state={"weights":w}
            else:
                hidden=int(self.config.get("hidden",max(3,len(self.features)*2)));rng=random.Random(int(self.config.get("seed",7)))
                w1=[[rng.uniform(-0.2,0.2) for _ in range(len(self.features)+1)] for _ in range(hidden)]
                w2=[rng.uniform(-0.2,0.2) for _ in range(hidden+1)]
                for _ in range(epochs):
                    for row,target in zip(x,y):
                        h=[math.tanh(w[0]+sum(a*b for a,b in zip(w[1:],row))) for w in w1]
                        out=w2[0]+sum(a*b for a,b in zip(w2[1:],h));err=out-float(target)
                        delta=[err]+[err*v for v in h]
                        dh=[err*w2[j+1]*(1-v*v) for j,v in enumerate(h)]
                        w2=[v-rate*g for v,g in zip(w2,delta)]
                        for j in range(hidden):
                            grad=[dh[j]]+[dh[j]*v for v in row];w1[j]=[a-rate*b for a,b in zip(w1[j],grad)]
                self.state={"w1":w1,"w2":w2}
        elif self.kind=="knn":
            k=int(self.config.get("k",3))
            if not 1<=k<=len(x):raise ValueError("k must be between 1 and sample count")
            self.state={"x":x,"y":y,"k":k}
        elif self.kind=="tree":self.state={"tree":_tree(x,y,int(self.config.get("max_depth",5)))}
        elif self.kind=="kmeans":
            k=int(self.config.get("clusters",3));iterations=int(self.config.get("epochs",50))
            if not 1<=iterations<=10000:raise ValueError("k-means epochs must be between 1 and 10000")
            if not 1<=k<=len(x):raise ValueError("clusters must be between 1 and sample count")
            centers=[list(v) for v in x[:k]]
            for _ in range(iterations):
                groups=[[] for _ in centers]
                for row in x:groups[min(range(k),key=lambda i:sum((a-b)**2 for a,b in zip(row,centers[i])))].append(row)
                for i,g in enumerate(groups):
                    if g:centers[i]=[sum(r[j] for r in g)/len(g) for j in range(len(self.features))]
            self.state={"centers":centers}
        else:raise ValueError("Unknown ML algorithm")
        self.state["trained"]=True;return self
    def predict(self,record):
        if not self.state.get("trained"):raise ValueError("Model has not been trained")
        row=[float(record[n]) for n in self.features]
        if self.kind=="linear":
            w=self.state["weights"];return w[0]+sum(a*b for a,b in zip(w[1:],row))
        if self.kind=="logistic":
            w=self.state["weights"];z=w[0]+sum(a*b for a,b in zip(w[1:],row));return 1/(1+math.exp(-max(-35,min(35,z))))
        if self.kind=="neural":
            h=[math.tanh(w[0]+sum(a*b for a,b in zip(w[1:],row))) for w in self.state["w1"]];w=self.state["w2"]
            return w[0]+sum(a*b for a,b in zip(w[1:],h))
        if self.kind=="knn":
            nearest=sorted(range(len(self.state["x"])),key=lambda i:sum((a-b)**2 for a,b in zip(row,self.state["x"][i])))[:self.state["k"]]
            votes={}
            for i in nearest:votes[self.state["y"][i]]=votes.get(self.state["y"][i],0)+1
            return max(votes,key=votes.get)
        if self.kind=="tree":return _tree_predict(self.state["tree"],row)
        if self.kind=="kmeans":return min(range(len(self.state["centers"])),key=lambda i:sum((a-b)**2 for a,b in zip(row,self.state["centers"][i])))
    def evaluate(self,data):
        rows=_rows(data)
        if not rows:raise ValueError("Evaluation data is empty")
        if self.kind=="kmeans":raise ValueError("k-means is unsupervised and does not have supervised evaluation metrics")
        actual=[r[self.target] for r in rows];pred=[self.predict(r) for r in rows]
        if self.kind in ("linear","neural"):
            mean=sum(float(x) for x in actual)/len(actual);ss=sum((float(a)-float(p))**2 for a,p in zip(actual,pred));total=sum((float(a)-mean)**2 for a in actual)
            return {"mse":ss/len(actual),"r2":1-ss/total if total else 0.0}
        correct=sum((float(a)>=0.5)==(p>=0.5) if self.kind=="logistic" else a==p for a,p in zip(actual,pred))
        return {"accuracy":correct/len(actual)}
    def save(self,path):
        p=(self.root/str(path)).resolve()
        try:p.relative_to(self.root)
        except ValueError:raise PermissionError("Model path escapes the project directory")
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps({"format":"luma-ml-1","kind":self.kind,"config":self.config,"features":self.features,"target":self.target,"state":self.state}),encoding="utf-8")
        return str(p)
    def luma_property(self,name):
        methods={"train":(lambda m,d:m.train(d),1,1),"predict":(lambda m,d:m.predict(d),1,1),"evaluate":(lambda m,d:m.evaluate(d),1,1),"save":(lambda m,p:m.save(p),1,1)}
        if name in methods:
            fn,lo,hi=methods[name];return BoundMethod(name,self,fn,lo,hi)
        if name=="features":return list(self.features)
        if name=="trained":return bool(self.state.get("trained"))
        raise AttributeError(name)
def build_ml(interpreter,root):
    def create(kind,config=None):return Model(kind,config or {},root)
    def load(path):
        p=(Path(root).resolve()/str(path)).resolve()
        try:p.relative_to(Path(root).resolve())
        except ValueError:raise PermissionError("Model path escapes the project directory")
        data=json.loads(p.read_text(encoding="utf-8"))
        if data.get("format")!="luma-ml-1" or data.get("kind") not in ("linear","logistic","neural","knn","tree","kmeans"):raise ValueError("Unsupported LUMA model file")
        model=Model(data["kind"],data["config"],root);model.features=data["features"];model.target=data["target"];model.state=data["state"];return model
    def split(data,ratio=0.8,seed=7):
        rows=list(_rows(data))
        if len(rows)<2 or not 0< float(ratio)<1:raise ValueError("split requires at least two rows and a ratio between 0 and 1")
        random.Random(int(seed)).shuffle(rows);cut=max(1,min(len(rows)-1,int(len(rows)*float(ratio))))
        return {"train":rows[:cut],"test":rows[cut:]}
    out={name:NativeFunction("ml."+name,lambda config=None,k=kind:create(k,config),0,1) for name,kind in [("linear_regression","linear"),("logistic_regression","logistic"),("knn","knn"),("decision_tree","tree"),("kmeans","kmeans"),("neural_network","neural")]}
    out.update({"load":NativeFunction("ml.load",load,1,1),"split":NativeFunction("ml.split",split,1,3)})
    return out
