from __future__ import annotations
import csv
from pathlib import Path
from .runtime import BoundMethod, NativeFunction

class Table:
    def __init__(self,rows,interpreter=None):
        if not isinstance(rows,list) or any(not isinstance(r,dict) for r in rows):raise ValueError("Table rows must be a list of objects")
        self._rows=[dict(r) for r in rows];self.interpreter=interpreter
        self.columns=list(dict.fromkeys(k for row in rows for k in row))
    @property
    def rows(self):return [dict(r) for r in self._rows]
    def where(self,predicate):
        if self.interpreter is None:raise ValueError("Table has no LUMA callback context")
        return Table([r for r in self._rows if self.interpreter.truthy(self.interpreter.invoke_luma(predicate,[dict(r)]))],self.interpreter)
    def sort_by(self,column,descending=False):
        if column not in self.columns:raise ValueError(f"Unknown column '{column}'")
        def key(row):
            value=row.get(column)
            if value is None:return (1,0,0)
            if isinstance(value,(int,float)) and not isinstance(value,bool):return (0,0,float(value))
            try:return (0,0,float(value))
            except (TypeError,ValueError):return (0,1,str(value))
        return Table(sorted(self._rows,key=key,reverse=bool(descending)),self.interpreter)
    def sum(self,column):return sum(float(r[column]) for r in self._rows if r.get(column) not in (None,""))
    def average(self,column):
        values=[float(r[column]) for r in self._rows if r.get(column) not in (None,"")]
        return sum(values)/len(values) if values else None
    def median(self,column):
        values=sorted(float(r[column]) for r in self._rows if r.get(column) not in (None,""))
        if not values:return None
        n=len(values);return values[n//2] if n%2 else (values[n//2-1]+values[n//2])/2
    def drop_missing(self,columns=None):
        cols=list(columns or self.columns)
        return Table([r for r in self._rows if all(r.get(c) not in (None,"") for c in cols)],self.interpreter)
    def fill_missing(self,value,columns=None):
        cols=list(columns or self.columns)
        return Table([{**r,**{c:value for c in cols if r.get(c) in (None,"")}} for r in self._rows],self.interpreter)
    def count(self):return len(self._rows)
    def group_by(self,column):
        groups={}
        for row in self._rows:groups.setdefault(str(row.get(column)),[]).append(dict(row))
        return {key:Table(rows,self.interpreter) for key,rows in groups.items()}
    def luma_property(self,name):
        methods={"where":(lambda t,p:t.where(p),1,1),"sort_by":(lambda t,c,d=False:t.sort_by(c,d),1,2),"sum":(lambda t,c:t.sum(c),1,1),"average":(lambda t,c:t.average(c),1,1),"median":(lambda t,c:t.median(c),1,1),"drop_missing":(lambda t,c=None:t.drop_missing(c),0,1),"fill_missing":(lambda t,v,c=None:t.fill_missing(v,c),1,2),"count":(lambda t:t.count(),0,0),"group_by":(lambda t,c:t.group_by(c),1,1)}
        if name in methods:
            fn,lo,hi=methods[name];return BoundMethod(name,self,fn,lo,hi)
        if name=="rows":return self.rows
        if name=="columns":return list(self.columns)
        raise AttributeError(name)
def build_data(interpreter,root):
    base=Path(root).resolve()
    def safe(path):
        p=(base/str(path)).resolve()
        try:p.relative_to(base)
        except ValueError:raise PermissionError("Data path escapes the project directory")
        return p
    def read_csv(path):
        with safe(path).open("r",encoding="utf-8-sig",newline="") as f:return Table(list(csv.DictReader(f)),interpreter)
    def write_csv(table,path):
        rows=table.rows if isinstance(table,Table) else table
        if not rows:return 0
        if not all(isinstance(r,dict) for r in rows):raise ValueError("write_csv expects rows as objects")
        columns=list(dict.fromkeys(k for row in rows for k in row));p=safe(path);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=columns);writer.writeheader();writer.writerows(rows)
        return len(rows)
    return {"read_csv":NativeFunction("data.read_csv",read_csv,1,1),"write_csv":NativeFunction("data.write_csv",write_csv,2,2),"table":NativeFunction("data.table",lambda rows:Table(rows,interpreter),1,1)}
