from __future__ import annotations
import argparse, json, os, re, sys, urllib.error, urllib.request
from pathlib import Path
try:import tomllib
except ImportError:import tomli as tomllib
def _config(root):
    path=root/"luma.toml"
    try:data=tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError,ValueError) as exc:raise ValueError(f"Cannot read luma.toml: {exc}")
    cfg=data.get("ai",{})
    return {"model":(os.getenv("LUMA_AI_MODEL","") if str(cfg.get("model","")).startswith("your-") else cfg.get("model")) or os.getenv("LUMA_AI_MODEL",""),"base_url":str(cfg.get("base-url") or os.getenv("LUMA_AI_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),"api_key_env":cfg.get("api-key-env","OPENAI_API_KEY")}
def _env(path):
    if not path.is_file():return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line=raw.strip()
        if not line or line.startswith("#") or "=" not in line:continue
        k,v=line.split("=",1);k=k.strip();v=v.strip()
        if not k or not k.replace("_","a").isalnum() or k[0].isdigit():continue
        if len(v)>1 and v[0]==v[-1] and v[0] in ("'",'"'):v=v[1:-1]
        os.environ.setdefault(k,v)
def _get_models(cfg):
    headers={"Accept":"application/json"};key=os.getenv(cfg["api_key_env"],"")
    if key:headers["Authorization"]="Bearer "+key
    req=urllib.request.Request(cfg["base_url"]+"/models",headers=headers)
    with urllib.request.urlopen(req,timeout=10) as response:payload=json.loads(response.read(2*1024*1024).decode("utf-8"))
    return [str(x.get("id","")) for x in payload.get("data",[]) if x.get("id")]
def init_project(name,parent):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",name):raise ValueError("Project name must be 1–64 letters, numbers, hyphens or underscores")
    root=(parent/name).resolve()
    if root.exists():raise FileExistsError(f"Path already exists: {root}")
    (root/"src").mkdir(parents=True)
    (root/"luma.toml").write_text('[project]\nname = "'+name+'"\nentry-point = "src/main.luma"\n\n[ai]\nmodel = "your-chat-model"\napi-key-env = "OPENAI_API_KEY"\n',encoding="utf-8")
    (root/".env.example").write_text("OPENAI_API_KEY=\nLUMA_AI_MODEL=\nLUMA_AI_BASE_URL=https://api.openai.com/v1\n",encoding="utf-8")
    (root/"src/main.luma").write_text('import std.ai\nlet assistant = std.ai.assistant({model: "your-chat-model", instructions: "You are a helpful assistant."})\nsay assistant.ask("Explain what computers do.")\n',encoding="utf-8")
    (root/"README.md").write_text("# "+name+"\n\nCopy .env.example to .env, set your provider key and model, then run `luma ai run`. Never commit .env.\n",encoding="utf-8")
    return root
def main(argv=None):
    parser=argparse.ArgumentParser(prog="luma ai",description="LUMA AI project and provider tools")
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("init");p.add_argument("name",nargs="?",default="luma-ai")
    sub.add_parser("test");sub.add_parser("models")
    p=sub.add_parser("run");p.add_argument("file",nargs="?")
    p=sub.add_parser("evaluate");p.add_argument("model");p.add_argument("data")
    args=parser.parse_args(argv);root=Path.cwd()
    try:
        if args.command=="init":
            print(f"Created {init_project(args.name,root)}");return 0
        _env(root/".env");cfg=_config(root)
        if args.command in ("test","models"):
            if (not cfg["model"] or cfg["model"].startswith("your-")) and args.command=="test":raise ValueError("Set a real model in [ai].model or LUMA_AI_MODEL")
            try:models=_get_models(cfg)
            except (urllib.error.URLError,urllib.error.HTTPError,TimeoutError,OSError,ValueError) as exc:
                if args.command=="test":raise RuntimeError(f"Provider check failed: {exc}") from None
                print(f"Could not discover models at {cfg['base_url']}: {exc}",file=sys.stderr);return 1
            if args.command=="models":print("\n".join(models) if models else "Provider returned no models");return 0
            print(f"Provider reachable; configured model: {cfg['model']}");return 0
        if args.command=="run":
            from .cli import compile_source
            from .interpreter import Interpreter
            filename=args.file or "src/main.luma";path=Path(filename);source=path.read_text(encoding="utf-8")
            Interpreter(source=source,filename=str(path.resolve())).run(compile_source(source,str(path)));return 0
        if args.command=="evaluate":
            from .ml import build_ml
            from .data import build_data
            from .interpreter import Interpreter
            interpreter=Interpreter();model=build_ml(interpreter,root)["load"].call([args.model])
            table=build_data(interpreter,root)["read_csv"].call([args.data])
            print(json.dumps(model.evaluate(table),indent=2));return 0
    except Exception as exc:
        print(f"luma ai: {exc}",file=sys.stderr);return 1
    return 0
