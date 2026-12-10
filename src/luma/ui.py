"""LUMA UI: declarative components, reactive state and a Tk desktop renderer."""
from __future__ import annotations
import json, sys, traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

class UIError(Exception): pass

@dataclass
class State:
    value: Any
    listeners: list[Callable[[Any], None]] = field(default_factory=list)
    def set(self,value):
        self.value=value
        for callback in tuple(self.listeners):callback(value)
        return value
    def subscribe(self,callback):
        self.listeners.append(callback);callback(self.value)
        return lambda:self.listeners.remove(callback) if callback in self.listeners else None
    def luma_property(self,name):
        if name=="value":return self.value
        if name=="update":return _native("state.update",self.set,1,1)
        raise AttributeError(name)

@dataclass
class Component:
    kind:str
    props:dict[str,Any]=field(default_factory=dict)
    children:list[Any]=field(default_factory=list)
    callback:Any=None
    callback_args:list[Any]=field(default_factory=list)

@dataclass
class WindowSpec:
    props:dict[str,Any]
    child:Component

def _native(name,fn,minimum,maximum=None):
    from .runtime import NativeFunction
    return NativeFunction(name,fn,minimum,maximum)

def component(kind,*args):
    props={};children=[];callback=None;callback_args=[]
    if kind=="window":
        if len(args)<2 or not isinstance(args[0],dict) or not isinstance(args[1],Component):raise UIError("window(options, content) expects an options object and component")
        return WindowSpec(dict(args[0]),args[1])
    if kind=="list_view":
        if len(args)<2:raise UIError("list_view(state, render_function) expects a state and LUMA renderer function")
        props["binding"]=args[0];props["renderer"]=args[1]
        if len(args)>2 and isinstance(args[2],dict):props.update(args[2])
    elif kind=="table":
        if args:props["rows"]=args[0]
        if len(args)>1 and isinstance(args[1],dict):props.update(args[1])
    elif kind in ("column","row","container","card","scroll","navbar","menu","tabs","dialog"):
        if args and isinstance(args[0],list):children=args[0]
        if len(args)>1 and isinstance(args[-1],dict):props.update(args[-1])
    elif kind in ("label","heading","icon","image"):
        if args:props["value"]=args[0]
        if kind=="label" and any(isinstance(x,State) for x in args):props["parts"]=args[:-1] if args and isinstance(args[-1],dict) else args
        if len(args)>1 and isinstance(args[-1],dict):props.update(args[-1])
    elif kind in ("button","menu_item"):
        if len(args)<2:raise UIError(f"{kind}(label, handler[, args][, options]) expects a LUMA function")
        props["value"]=args[0];callback=args[1]
        if len(args)>2 and isinstance(args[2],list):callback_args=args[2]
        if len(args)>2 and isinstance(args[-1],dict):props.update(args[-1])
    elif kind in ("text_input","password_input","checkbox","slider","radio_group","dropdown"):
        if not args:raise UIError(f"{kind} requires a state value")
        props["binding"]=args[0]
        if len(args)>1 and isinstance(args[1],dict):props.update(args[1])
        if len(args)>1 and isinstance(args[1],list):props["options"]=args[1]
        if len(args)>2 and isinstance(args[-1],dict):props.update(args[-1])
    elif kind=="progress":
        props["value"]=args[0] if args else 0
        if len(args)>1 and isinstance(args[-1],dict):props.update(args[-1])
    elif kind=="spacer":
        if args and isinstance(args[0],dict):props.update(args[0])
    else:raise UIError(f"Unknown LUMA UI component '{kind}'")
    if kind in ("column","row","container","card","scroll","navbar","menu","tabs","dialog","list_view","table"):
        if any(not isinstance(child,Component) for child in children):raise UIError(f"{kind} children must be components")
    return Component(kind,props,children,callback,callback_args)

class PersistentStore:
    def __init__(self,root,path):
        root=Path(root).resolve();base=(root/"data").resolve();target=(base/str(path)).resolve()
        try:target.relative_to(base)
        except ValueError:raise UIError("application data path must stay inside data/")
        self.path=target
    def load(self,default=None):
        if not self.path.exists():return default
        try:return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError,ValueError) as exc:raise UIError(f"cannot load application data: {exc}")
    def save(self,value):
        self.path.parent.mkdir(parents=True,exist_ok=True);temporary=self.path.with_suffix(self.path.suffix+".tmp")
        try:
            temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8");temporary.replace(self.path)
        except (OSError,TypeError,ValueError) as exc:
            temporary.unlink(missing_ok=True);raise UIError(f"cannot save application data: {exc}")
        return True
    def luma_property(self,name):
        if name=="load":return _native("storage.load",self.load,0,1)
        if name=="save":return _native("storage.save",self.save,1,1)
        raise AttributeError(name)

class MockWidget:
    def __init__(self,component,parent=None):self.component=component;self.parent=parent;self.children=[];self.destroyed=False
    def destroy(self):
        self.destroyed=True
        for child in self.children:child.destroy()

class MockRenderer:
    def __init__(self,interpreter=None):self.interpreter=interpreter;self.root=None;self.widgets=[];self.errors=[]
    def render(self,tree):
        if isinstance(tree,WindowSpec):tree=tree.child
        self.root=self._build(tree);return self.root
    def _build(self,comp,parent=None):
        widget=MockWidget(comp,parent);self.widgets.append(widget)
        widget.children=[self._build(child,widget) for child in comp.children]
        if comp.kind=="list_view":
            binding=comp.props.get("binding");renderer=comp.props.get("renderer");filter_state=comp.props.get("filter")
            def update(items):
                for child in widget.children:child.destroy()
                widget.children=[]
                visible=list(items or [])
                if isinstance(filter_state,State):
                    mode=filter_state.value
                    if mode=="active":visible=[item for item in visible if isinstance(item,dict) and not item.get("done",False)]
                    elif mode=="completed":visible=[item for item in visible if isinstance(item,dict) and item.get("done",False)]
                for item in visible:
                    if renderer is not None and self.interpreter:child=self.interpreter.invoke_luma(renderer,[item])
                    else:child=Component("label",{"value":item})
                    widget.children.append(self._build(child,widget))
            if isinstance(binding,State):binding.subscribe(update)
            else:update(binding)
            if isinstance(filter_state,State):filter_state.subscribe(lambda _v:update(binding.value if isinstance(binding,State) else binding))
        return widget
    def find(self,kind):return [w for w in self.widgets if w.component.kind==kind and not w.destroyed]
    def click(self,widget):
        if widget.component.callback and self.interpreter:
            try:return self.interpreter.invoke_luma(widget.component.callback,widget.component.callback_args)
            except Exception as exc:self.errors.append(str(exc));raise
    def close(self):pass

class TkRenderer:
    def __init__(self,interpreter,root_path,dev=False):
        try:
            import tkinter as tk
            from tkinter import ttk,messagebox,filedialog
        except ImportError as exc:raise UIError("Tkinter is unavailable. Install Python with Tcl/Tk support.") from exc
        self.tk=tk;self.ttk=ttk;self.messagebox=messagebox;self.filedialog=filedialog
        self.interpreter=interpreter;self.root_path=Path(root_path).resolve();self.dev=dev;self.root=None;self.images=[];self.errors=[]
    def _text(self,value):
        if isinstance(value,State):return str(value.value)
        if isinstance(value,(list,tuple)):return "".join(self._text(x) for x in value)
        return str(value)
    def _error(self,exc):
        self.errors.append(str(exc));print(str(exc),file=sys.stderr)
        if self.dev:traceback.print_exc()
        try:self.messagebox.showerror("LUMA application error",str(exc),parent=self.root)
        except Exception:pass
    def _callback(self,fn,args):
        def run():
            try:self.interpreter.invoke_luma(fn,args)
            except Exception as exc:self._error(exc)
        return run
    def render(self,spec):
        tk=self.tk;p=spec.props
        try:self.root=tk.Tk()
        except tk.TclError as exc:raise UIError(f"cannot open a desktop window: {exc}") from exc
        self.root.title(str(p.get("title","LUMA application")))
        self.root.geometry(f'{int(p.get("width",900))}x{int(p.get("height",640))}')
        self.root.minsize(int(p.get("min_width",320)),int(p.get("min_height",240)))
        if p.get("icon"):
            try:
                icon=tk.PhotoImage(file=str((self.root_path/p["icon"]).resolve()));self.root.iconphoto(True,icon);self.images.append(icon)
            except Exception as exc:self._error(UIError(f"cannot load app icon: {exc}"))
        menu_spec=p.get("menu")
        if isinstance(menu_spec,Component) and menu_spec.kind=="menu":
            bar=tk.Menu(self.root)
            for item in menu_spec.children:
                if item.kind=="menu_item":
                    bar.add_command(label=str(item.props.get("value","")),command=self._callback(item.callback,item.callback_args))
            self.root.configure(menu=bar)
        self._build(spec.child,self.root,fill="both",expand=True)
        return self.root
    def _children(self,parent,children,side):
        for child in children:self._build(child,parent,side=side,fill="x" if side=="top" else "y",expand=True)
    def _build(self,c,parent,side="top",fill="x",expand=False):
        tk=self.tk;ttk=self.ttk;p=c.props;kind=c.kind
        if kind=="dialog":
            dialog=tk.Toplevel(parent);dialog.title(str(p.get("title","LUMA dialog")));dialog.transient(self.root);dialog.grab_set()
            self._children(dialog,c.children,"top");return dialog
        if kind in ("column","row","container","card","navbar","menu","scroll","tabs","list_view","table"):
            frame=ttk.Frame(parent,padding=p.get("padding",8))
            frame.pack(side=side,fill=p.get("fill",fill),expand=p.get("expand",expand),padx=p.get("gap",0),pady=p.get("gap",0))
            if kind in ("column","row","container","card","navbar","menu","dialog"):
                if kind=="card":frame.configure(relief="ridge",borderwidth=1)
                self._children(frame,c.children,"left" if kind=="row" else "top")
            elif kind=="scroll":
                canvas=tk.Canvas(frame,highlightthickness=0);bar=ttk.Scrollbar(frame,orient="vertical",command=canvas.yview)
                inner=ttk.Frame(canvas);inner.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
                canvas.create_window((0,0),window=inner,anchor="nw");canvas.configure(yscrollcommand=bar.set)
                canvas.pack(side="left",fill="both",expand=True);bar.pack(side="right",fill="y");self._children(inner,c.children,"top")
            elif kind=="tabs":
                book=ttk.Notebook(frame);book.pack(fill="both",expand=True)
                for i,child in enumerate(c.children):
                    page=ttk.Frame(book);book.add(page,text=str(child.props.get("title",f"Tab {i+1}")));self._build(child,page,fill="both",expand=True)
            elif kind=="list_view":self._render_list(frame,c)
            elif kind=="table":self._render_table(frame,c)
            return frame
        if kind in ("label","heading","icon"):
            value=p.get("parts",p.get("value",""));label=ttk.Label(parent,text=self._text(value),font=("TkDefaultFont",int(p.get("size",22 if kind=="heading" else 11)),"bold" if kind=="heading" else "normal"),wraplength=p.get("wrap",0))
            label.pack(side=side,fill=fill,padx=p.get("padding",2),pady=p.get("gap",2))
            if isinstance(value,State):value.subscribe(lambda v,w=label:w.configure(text=self._text(v)))
            elif isinstance(value,(list,tuple)):
                states=[x for x in value if isinstance(x,State)]
                for state in states:state.subscribe(lambda _v,w=label,vals=value:w.configure(text=self._text(vals)))
            return label
        if kind=="button":widget=ttk.Button(parent,text=self._text(p.get("value","Button")),command=self._callback(c.callback,c.callback_args))
        elif kind in ("text_input","password_input"):
            binding=p.get("binding");var=tk.StringVar(value=str(binding.value if isinstance(binding,State) else binding or ""))
            widget=ttk.Entry(parent,textvariable=var,show="*" if kind=="password_input" else "")
            if isinstance(binding,State):var.trace_add("write",lambda *_:binding.set(var.get()))
        elif kind=="checkbox":
            binding=p.get("binding");var=tk.BooleanVar(value=bool(binding.value) if isinstance(binding,State) else False)
            widget=ttk.Checkbutton(parent,text=str(p.get("label","")),variable=var,command=lambda:binding.set(var.get()) if isinstance(binding,State) else None)
        elif kind=="slider":
            binding=p.get("binding");var=tk.DoubleVar(value=float(binding.value) if isinstance(binding,State) else 0)
            widget=ttk.Scale(parent,from_=p.get("min",0),to=p.get("max",100),variable=var,command=lambda v:binding.set(float(v)) if isinstance(binding,State) else None)
        elif kind in ("radio_group","dropdown"):
            binding=p.get("binding");options=p.get("options",[])
            var=tk.StringVar(value=str(binding.value if isinstance(binding,State) else (options[0] if options else "")))
            if kind=="dropdown":
                widget=ttk.Combobox(parent,textvariable=var,values=options,state="readonly")
                widget.bind("<<ComboboxSelected>>",lambda e:binding.set(var.get()) if isinstance(binding,State) else None)
            else:
                widget=ttk.Frame(parent)
                for option in options:ttk.Radiobutton(widget,text=str(option),value=option,variable=var,command=lambda v=option:binding.set(v) if isinstance(binding,State) else None).pack(side="left")
        elif kind=="progress":widget=ttk.Progressbar(parent,maximum=p.get("max",100),value=p.get("value",0))
        elif kind=="image":
            path=(self.root_path/str(p.get("value",""))).resolve()
            try:
                path.relative_to(self.root_path);photo=tk.PhotoImage(file=str(path));self.images.append(photo);widget=ttk.Label(parent,image=photo)
            except Exception as exc:widget=ttk.Label(parent,text=f"[image unavailable: {exc}]")
        elif kind=="spacer":widget=ttk.Frame(parent,height=int(p.get("height",12)),width=int(p.get("width",12)))
        else:widget=ttk.Label(parent,text=f"Unsupported component: {kind}")
        widget.pack(side=side,fill=fill,padx=p.get("padding",2),pady=p.get("gap",3),expand=p.get("expand",False))
        if kind=="button" and p.get("shortcut"):self.root.bind(p["shortcut"],lambda e:self._callback(c.callback,c.callback_args)())
        return widget
    def _render_list(self,frame,c):
        holder=self.ttk.Frame(frame);holder.pack(fill="both",expand=True);binding=c.props.get("binding");renderer=c.props.get("renderer")
        filter_state=c.props.get("filter")
        def update(items):
            for child in holder.winfo_children():child.destroy()
            items=list(items or [])
            if isinstance(filter_state,State):
                mode=filter_state.value
                if mode=="active":items=[item for item in items if isinstance(item,dict) and not item.get("done",False)]
                elif mode=="completed":items=[item for item in items if isinstance(item,dict) and item.get("done",False)]
            for item in items:
                if renderer is not None:
                    try:
                        child=self.interpreter.invoke_luma(renderer,[item])
                        if isinstance(child,Component):self._build(child,holder,fill="x",expand=True)
                    except Exception as exc:self._error(exc)
                else:self.ttk.Label(holder,text=self._text(item)).pack(anchor="w")
        if isinstance(binding,State):binding.subscribe(update)
        else:update(binding)
        if isinstance(filter_state,State):filter_state.subscribe(lambda _v:update(binding.value if isinstance(binding,State) else binding))
    def _render_table(self,frame,c):
        tree=self.ttk.Treeview(frame,show="headings");tree.pack(fill="both",expand=True);rows=c.props.get("rows",[])
        if isinstance(rows,State):rows=rows.value
        if rows:
            cols=list(rows[0].keys()) if isinstance(rows[0],dict) else [str(i) for i in range(len(rows[0]))]
            tree["columns"]=cols
            for col in cols:tree.heading(col,text=col)
            for row in rows:tree.insert("","end",values=[row.get(col,"") for col in cols] if isinstance(row,dict) else row)
    def run(self,spec):self.render(spec);self.root.mainloop()

class UIRuntime:
    def __init__(self,interpreter,root_path,backend="tk",dev=False):
        self.interpreter=interpreter;self.root_path=Path(root_path).resolve();self.backend=backend;self.dev=dev;self.last_renderer=None;self._install()
    def _install_one(self,name,fn,minimum,maximum=None):self.interpreter.globals.define(name,_native(name,fn,minimum,maximum),True)
    def _install(self):
        names=("window","column","row","container","card","scroll","navbar","menu","menu_item","tabs","dialog","list_view","table","label","heading","icon","image","button","text_input","password_input","checkbox","slider","radio_group","dropdown","progress","spacer")
        for name in names:self._install_one(name,lambda *args,_name=name:component(_name,*args),0,None)
        self._install_one("state",lambda value:State(value),1,1)
        self._install_one("storage",lambda path:PersistentStore(self.root_path,path),1,1)
        self._install_one("show",self.show,1,1);self._install_one("open_file",self.open_file,0,1);self._install_one("save_file",self.save_file,0,1)
        self._install_one("clipboard",self.clipboard,1,1);self._install_one("notify",self.notify,1,2);self._install_one("navigate",self.navigate,2,2)
    def show(self,spec):
        if not isinstance(spec,WindowSpec):raise UIError("show() expects a window(options, content)")
        if self.backend=="mock":self.last_renderer=MockRenderer(self.interpreter);return self.last_renderer.render(spec)
        self.last_renderer=TkRenderer(self.interpreter,self.root_path,self.dev);self.last_renderer.run(spec);return None
    def open_file(self,filters=None):
        if self.backend=="mock":return None
        return self.last_renderer.filedialog.askopenfilename(filetypes=filters or [("All files","*.*")])
    def save_file(self,filters=None):
        if self.backend=="mock":return None
        return self.last_renderer.filedialog.asksaveasfilename(filetypes=filters or [("All files","*.*")])
    def clipboard(self,value):
        if self.backend=="mock":return str(value)
        root=self.last_renderer.root;root.clipboard_clear();root.clipboard_append(str(value));return True
    def notify(self,title,message=""):
        if self.backend=="mock":return True
        if not self.last_renderer:raise UIError("show a window before sending a notification")
        self.last_renderer.messagebox.showinfo(str(title),str(message),parent=self.last_renderer.root);return True
    def navigate(self,route,screen):
        if not isinstance(screen,Component):raise UIError("navigate expects a component screen")
        if self.backend=="mock":
            if self.last_renderer:self.last_renderer.root.component=screen
            return screen
        if not self.last_renderer or not self.last_renderer.root:raise UIError("no active LUMA UI window")
        root=self.last_renderer.root
        for child in root.winfo_children():child.destroy()
        self.last_renderer._build(screen,root,fill="both",expand=True);return screen
