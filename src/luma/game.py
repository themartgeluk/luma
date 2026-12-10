"""LUMA Engine: backend-independent 2D simulation with a Tk Canvas renderer."""
from __future__ import annotations
import argparse, math, shutil, sys, time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

class GameError(Exception): pass

@dataclass
class Vec2:
    x: float = 0.0
    y: float = 0.0

@dataclass
class Body:
    velocity: Vec2 = field(default_factory=Vec2)
    acceleration: Vec2 = field(default_factory=Vec2)
    gravity: Vec2 = field(default_factory=Vec2)
    friction: float = 0.0
    mass: float = 1.0
    static: bool = False
    def step(self, dt):
        if self.static: return
        self.velocity.x += (self.acceleration.x + self.gravity.x) * dt
        self.velocity.y += (self.acceleration.y + self.gravity.y) * dt
        drag=max(0.0,1.0-self.friction*dt)
        self.velocity.x*=drag; self.velocity.y*=drag

@dataclass
class Sprite:
    image: str|None=None
    x: float=0; y: float=0; width: float=32; height: float=32
    color: str="#e87932"; rotation: float=0; scale_x: float=1; scale_y: float=1
    visible: bool=True; layer: int=0; radius: float|None=None; trigger: bool=False
    body: Body|None=None; name: str="sprite"; _runtime: Any=field(default=None,repr=False)
    def move(self,dx,dy): self.x+=float(dx); self.y+=float(dy)
    def luma_property(self,name):
        from .runtime import NativeFunction
        if name=="move": return NativeFunction("sprite.move",self.move,2,2)
        if name=="destroy": return NativeFunction("sprite.destroy",lambda:self._runtime.remove(self),0,0)
        if name in ("x","y","width","height","rotation","scale_x","scale_y","visible","layer","color","name"): return getattr(self,name)
        raise AttributeError(name)
    def luma_set_property(self,name,value):
        if name not in ("x","y","width","height","rotation","scale_x","scale_y","visible","layer","color","name"):
            raise AttributeError(f"Sprite property {name!r} is not writable")
        if name in ("x","y","width","height","rotation","scale_x","scale_y"): value=float(value)
        if name=="layer": value=int(value)
        if name=="visible": value=bool(value)
        setattr(self,name,value)


@dataclass
class Animation:
    frames: list[Any]
    fps: float=8
    loop: bool=True
    elapsed: float=0
    index: int=0
    finished: bool=False
    def update(self,dt):
        if self.finished or not self.frames or self.fps<=0:return
        self.elapsed+=dt
        while self.elapsed>=1/self.fps:
            self.elapsed-=1/self.fps
            if self.index+1>=len(self.frames):
                if self.loop:self.index=0
                else:self.finished=True;return
            else:self.index+=1

def rect_intersects(a,b):
    return abs(a.x-b.x)*2 < a.width*a.scale_x+b.width*b.scale_x and abs(a.y-b.y)*2 < a.height*a.scale_y+b.height*b.scale_y

def circle_intersects(a,b):
    ar=a.radius if a.radius is not None else min(a.width*a.scale_x,a.height*a.scale_y)/2
    br=b.radius if b.radius is not None else min(b.width*b.scale_x,b.height*b.scale_y)/2
    return (a.x-b.x)**2+(a.y-b.y)**2 <= (ar+br)**2

def intersects(a,b,shape="rect"):
    if shape=="circle":return circle_intersects(a,b)
    if shape!="rect":raise GameError("collision shape must be 'rect' or 'circle'")
    return rect_intersects(a,b)

class Scene:
    def __init__(self,name):self.name=str(name);self.objects=[];self.paused=False;self.loaded=False
    def add(self,obj):
        if obj not in self.objects:self.objects.append(obj)
        return obj
    def remove(self,obj):
        if obj in self.objects:self.objects.remove(obj)

class MockBackend:
    def __init__(self):self.frames=[];self.closed=False
    def open(self,config):self.config=config
    def poll(self):return {}
    def draw(self,objects,camera,background):self.frames.append(([(o.name,o.x,o.y,o.visible) for o in objects],camera.x,camera.y,background))
    def close(self):self.closed=True

class TkCanvasBackend:
    def __init__(self):self.root=None;self.canvas=None;self.images={};self.keys=set();self.mouse=Vec2();self.buttons=set()
    def open(self,config):
        try:import tkinter as tk
        except Exception as exc:raise GameError("Tkinter is required for the LUMA desktop renderer") from exc
        self.tk=tk;self.root=tk.Tk();self.root.title(config.get("title","LUMA Game"))
        self.canvas=tk.Canvas(self.root,width=int(config.get("width",960)),height=int(config.get("height",540)),bg=config.get("background","#18202b"),highlightthickness=0);self.canvas.pack()
        self.root.bind("<KeyPress>",lambda e:self.keys.add(e.keysym.lower()))
        self.root.bind("<KeyRelease>",lambda e:self.keys.discard(e.keysym.lower()))
        self.canvas.bind("<Motion>",lambda e:(setattr(self.mouse,"x",e.x),setattr(self.mouse,"y",e.y)))
        self.canvas.bind("<ButtonPress-1>",lambda e:self.buttons.add("left"));self.canvas.bind("<ButtonRelease-1>",lambda e:self.buttons.discard("left"))
        self.canvas.bind("<ButtonPress-3>",lambda e:self.buttons.add("right"));self.canvas.bind("<ButtonRelease-3>",lambda e:self.buttons.discard("right"))
    def poll(self):
        try:self.root.update_idletasks();self.root.update()
        except self.tk.TclError:return {"quit":True}
        return {"keys":set(self.keys),"buttons":set(self.buttons),"mouse":(self.mouse.x,self.mouse.y)}
    def draw(self,objects,camera,background):
        self.canvas.delete("all");self.canvas.configure(bg=background)
        for o in sorted(objects,key=lambda item:item.layer):
            if not o.visible:continue
            x=o.x-camera.x;y=o.y-camera.y;w=o.width*o.scale_x;h=o.height*o.scale_y
            if o.image:
                path=str(Path(o.image).resolve())
                try:
                    if path not in self.images:self.images[path]=self.tk.PhotoImage(file=path)
                    self.canvas.create_image(x,y,image=self.images[path])
                except Exception as exc:raise GameError(f"Cannot load image {o.image!r}: {exc}") from exc
            else:self.canvas.create_rectangle(x-w/2,y-h/2,x+w/2,y+h/2,fill=o.color,outline="")
    def close(self):
        if self.root:
            try:self.root.destroy()
            except Exception:pass

class GameRuntime:
    def __init__(self,interpreter,root_path=".",backend=None,clock=time.perf_counter):
        self.interpreter=interpreter;self.root=Path(root_path).resolve();self.backend=backend or TkCanvasBackend();self.clock=clock\n        if hasattr(self.backend,"__dict__"):self.backend.project_root=self.root
        self.config={"title":"LUMA Game","width":960,"height":540,"background":"#18202b","fps":60}
        self.scenes={};self.scene=None;self.camera=Vec2();self.keys=set();self.mouse=Vec2();self.mouse_buttons=set()
        self.running=False;self.assets={};self.debug=False;self.frame_count=0;self.last_dt=0
        self._install()
    def _install_one(self,name,fn,lo,hi=None):
        from .runtime import NativeFunction
        self.interpreter.globals.define(name,NativeFunction(name,fn,lo,hi),True)
    def _install(self):
        for name,fn,lo,hi in [
            ("game",self.configure,0,1),("scene",self.create_scene,1,1),("sprite",self.create_sprite,1,2),
            ("add_to_scene",self.add_to_scene,1,2),("run_game",self.run,0,2),
            ("key_down",lambda k:str(k).lower() in self.keys,1,1),("mouse_down",lambda b:str(b).lower() in self.mouse_buttons,1,1),
            ("camera_move",self.camera_move,2,2),("collides",intersects,2,3),("physics",self.add_body,1,2),
            ("debug_draw",lambda enabled=True:setattr(self,"debug",bool(enabled)),0,1),("switch_scene",self.switch_scene,1,1)]:
            self._install_one(name,fn,lo,hi)
    def configure(self,options=None):
        if options is not None:
            if not isinstance(options,dict):raise GameError("game(options) expects an object")
            self.config.update(options)
        return self.config
    def create_scene(self,name):
        s=Scene(name);self.scenes[s.name]=s
        if self.scene is None:self.scene=s
        return s
    def create_sprite(self,path=None,options=None):
        o=options or {}
        if not isinstance(o,dict):raise GameError("sprite options must be an object")
        obj=Sprite(image=str(path) if path else None,x=float(o.get("x",self.config["width"]/2)),y=float(o.get("y",self.config["height"]/2)),
            width=float(o.get("width",32)),height=float(o.get("height",32)),color=str(o.get("color","#e87932")),
            rotation=float(o.get("rotation",0)),scale_x=float(o.get("scale",1)),scale_y=float(o.get("scale",1)),
            layer=int(o.get("layer",0)),name=str(o.get("name","sprite")))
        obj._runtime=self
        if obj.image:
            p=(self.root/obj.image).resolve()
            try:p.relative_to(self.root)
            except ValueError:raise GameError("asset path must stay inside the project")
            if not p.is_file():raise GameError(f"asset not found: {obj.image}")
            self.assets[obj.image]=p
        if self.scene:self.scene.add(obj)
        return obj
    def add_to_scene(self,obj,scene=None):
        target=scene or self.scene
        if not isinstance(target,Scene):raise GameError("add_to_scene expects a scene")
        return target.add(obj)
    def remove(self,obj):
        for s in self.scenes.values():s.remove(obj)
    def add_body(self,obj,options=None):
        if not isinstance(obj,Sprite):raise GameError("physics expects a sprite")
        o=options or {};obj.body=Body(Vec2(*o.get("velocity",[0,0])),Vec2(*o.get("acceleration",[0,0])),Vec2(*o.get("gravity",[0,0])),
            float(o.get("friction",0)),max(.0001,float(o.get("mass",1))),bool(o.get("static",False)))
        return obj
    def camera_move(self,x,y):self.camera.x+=float(x);self.camera.y+=float(y)
    def switch_scene(self,name):
        if str(name) not in self.scenes:raise GameError(f"unknown scene {name!r}")
        self.scene=self.scenes[str(name)];return self.scene
    def _call(self,callback,*args):
        from . import ast_nodes as A
        return self.interpreter.evaluate(A.Call(1,1,A.Literal(1,1,callback),[A.Literal(1,1,a) for a in args]))
    def tick(self,dt,update=None):
        if not self.scene or self.scene.paused:return
        dt=min(max(float(dt),0),.1);self.last_dt=dt
        for o in tuple(self.scene.objects):
            if o.body:
                o.body.step(dt);o.x+=o.body.velocity.x*dt;o.y+=o.body.velocity.y*dt
        if update is not None:self._call(update,dt)
        self.frame_count+=1
    def step(self,dt,update=None):
        state=self.backend.poll();self.keys=state.get("keys",set());self.mouse_buttons=state.get("buttons",set());self.mouse=Vec2(*state.get("mouse",(0,0)))
        self.tick(dt,update)
        if self.scene:self.backend.draw(self.scene.objects,self.camera,self.config["background"])
        return not state.get("quit",False)
    def run(self,update=None,draw=None):
        if not self.scene:raise GameError("create a scene before run_game()")
        self.backend.open(self.config);self.running=True;previous=self.clock()
        try:
            while self.running:
                now=self.clock();dt=now-previous;previous=now
                if not self.step(dt,update):break
                if draw is not None:self._call(draw,dt)
                wait=1/max(1,float(self.config.get("fps",60)))-(self.clock()-now)
                if wait>0:time.sleep(min(wait,.01))
        finally:self.running=False;self.backend.close()
        return self.frame_count

def project_config(path):
    root=Path(path).resolve();manifest=root/"luma.toml"
    if not manifest.is_file():raise GameError("No luma.toml found. Run luma game init first.")
    try:import tomllib
    except ImportError:import tomli as tomllib
    data=tomllib.loads(manifest.read_text(encoding="utf-8"));entry=(root/data.get("project",{}).get("entry-point","src/main.luma")).resolve()
    try:entry.relative_to(root)
    except ValueError:raise GameError("entry-point must remain inside the project")
    if not entry.is_file():raise GameError(f"entry point not found: {entry}")
    return root,data,entry

def init_project(path,name=None):
    root=Path(path).resolve();name=name or root.name.lower().replace(" ","-")
    if root.exists() and any(root.iterdir()):raise GameError(f"Directory is not empty: {root}")
    for d in ("src","assets/images","assets/audio","assets/fonts","scenes"):(root/d).mkdir(parents=True,exist_ok=True)
    (root/"luma.toml").write_text(f'[project]\nname = "{name}"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n\n[game]\nwidth = 960\nheight = 540\nfps = 60\n',encoding="utf-8")
    (root/"src/main.luma").write_text('''game({title: "My LUMA Game", width: 960, height: 540, background: "#18202b"})
let main = scene("Main")
let player = sprite(nil, {x: 160, y: 240, width: 40, height: 40, color: "#e87932", name: "player"})
function update(delta)
    if key_down("right")
        player.move(220 * delta, 0)
    end
    if key_down("left")
        player.move(-220 * delta, 0)
    end
end
run_game(update)
''',encoding="utf-8")
    (root/"README.md").write_text(f"# {name}\n\nA LUMA Engine game. Run with `luma game dev`.\n",encoding="utf-8")
    return root

def run_project(path,dev=False,backend=None):
    from .interpreter import Interpreter
    from .lexer import lex
    from .parser import parse
    root,data,entry=project_config(path);source=entry.read_text(encoding="utf-8")
    runtime=GameRuntime(Interpreter(source=source,filename=str(entry)),root,backend=backend)
    runtime.interpreter.run(parse(lex(source,str(entry)),source,str(entry)))
    return runtime

def build_project(path,output=None):
    root,data,_=project_config(path);dest=Path(output).resolve() if output else root/"dist"/data.get("project",{}).get("name",root.name)
    if dest==root:raise GameError("build output cannot overwrite the project")
    if dest.exists():shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for part in ("luma.toml","README.md","src","assets","scenes"):
        p=root/part
        if p.is_dir():shutil.copytree(p,dest/part)
        elif p.is_file():shutil.copy2(p,dest/part)
    (dest/"BUILD-INFO.txt").write_text("LUMA Engine source bundle. Requires LUMA 0.9+ and Python 3.10+. Desktop rendering requires Tcl/Tk.\n",encoding="utf-8")
    return dest

def main(argv=None):
    p=argparse.ArgumentParser(prog="luma game",description="LUMA Engine 2D game tools");s=p.add_subparsers(dest="action",required=True)
    i=s.add_parser("init");i.add_argument("path",nargs="?",default="my-game");i.add_argument("--name")
    for action in ("dev","run"):
        q=s.add_parser(action);q.add_argument("path",nargs="?",default=".")
    b=s.add_parser("build");b.add_argument("path",nargs="?",default=".");b.add_argument("-o","--output")
    a=p.parse_args(argv)
    try:
        if a.action=="init":print(f"Created game project at {init_project(a.path,a.name)}")
        elif a.action in ("dev","run"):run_project(a.path,dev=a.action=="dev")
        else:print(f"Built source bundle: {build_project(a.path,a.output)}")
        return 0
    except (OSError,ValueError,GameError) as exc:print(str(exc),file=sys.stderr);return 1
