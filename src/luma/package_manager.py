from __future__ import annotations

import argparse
import base64
import hashlib
import getpass
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
try:
    import tomllib
except ImportError:
    import tomli as tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any

from . import __version__

DEFAULT_REGISTRY = "https://registry.luma-lang.org"
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
VERSION_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
class LPMError(Exception):
    pass

def parse_version(value: str) -> tuple[int, int, int]:
    m = VERSION_RE.fullmatch(str(value))
    if not m:
        raise LPMError(f"Invalid semantic version '{value}'; expected MAJOR.MINOR.PATCH")
    return tuple(map(int, m.groups()))

def satisfies(version: str, constraint: str) -> bool:
    v = parse_version(version)
    for raw in (constraint or "*").split(","):
        term = raw.strip()
        if not term or term == "*":
            continue
        op = next((x for x in (" >=", "<=", ">", "<", "=", "^", "~") if term.startswith(x.strip())), None)
        if op is None:
            op, wanted = "=", term
        else:
            wanted = term[len(op.strip()):].strip()
        w = parse_version(wanted)
        if op == "=" and v != w: return False
        if op == ">=" and v < w: return False
        if op == "<=" and v > w: return False
        if op == ">" and v <= w: return False
        if op == "<" and v >= w: return False
        if op == "^":
            upper = (w[0]+1,0,0) if w[0] else ((0,w[1]+1,0) if w[1] else (0,0,w[2]+1))
            if not (v >= w and v < upper): return False
        if op == "~":
            if not (v >= w and v < (w[0],w[1]+1,0)): return False
    return True

def read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as f: return tomllib.load(f)
    except FileNotFoundError:
        raise LPMError(f"Project manifest not found: {path}")
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise LPMError(f"Cannot read {path}: {exc}")

def manifest_name(data: dict[str, Any]) -> str:
    name = data.get("project", {}).get("name")
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        raise LPMError("luma.toml [project].name must be 1-64 lowercase letters, digits, '-' or '_' and start with a letter")
    return name

def validate_manifest(data: dict[str, Any], package: bool = False) -> tuple[str, str]:
    name = manifest_name(data)
    project = data.get("project", {})
    version = project.get("version")
    parse_version(version)
    for section in ("dependencies", "dev-dependencies"):
        deps = data.get(section, {})
        if not isinstance(deps, dict): raise LPMError(f"[{section}] must be a table")
        for dep, constraint in deps.items():
            if not NAME_RE.fullmatch(dep): raise LPMError(f"Invalid dependency name '{dep}'")
            if not isinstance(constraint, str): raise LPMError(f"Version requirement for '{dep}' must be a string")
            if constraint != "*":
                for term in constraint.split(","):
                    term=term.strip()
                    if term and term not in ("*",):
                        op=next((x for x in (">=","<=",">","<","=","^","~") if term.startswith(x)), "")
                        parse_version(term[len(op):].strip() if op else term)
    if "plugin" in data:
        plugin=data["plugin"]
        if not isinstance(plugin,dict): raise LPMError("[plugin] must be a table")
        allowed={"api-version","kind","entry-point","requires-luma","permissions","capabilities"}
        unknown=set(plugin)-allowed
        if unknown: raise LPMError("Unknown plugin field(s): "+", ".join(sorted(unknown)))
        required={"api-version","kind","entry-point"}
        missing=required-set(plugin)
        if missing: raise LPMError("Missing required plugin field(s): "+", ".join(sorted(missing)))
        if plugin["api-version"] != "1": raise LPMError("plugin.api-version must be the supported string '1'")
        if plugin["kind"] not in ("runtime","compiler","ide","tooling","native"): raise LPMError("plugin.kind must be runtime, compiler, ide, tooling or native")
        if not isinstance(plugin["entry-point"],str) or not plugin["entry-point"].strip():
            raise LPMError("plugin.entry-point must be a non-empty path string")
        plugin_entry=plugin["entry-point"]
        if (plugin_entry.startswith("/") or "\\" in plugin_entry or
                any(part in ("", ".", "..") for part in plugin_entry.split("/")) or
                ":" in plugin_entry.split("/")[0]):
            raise LPMError(f"Unsafe plugin entry-point path: {plugin_entry}")
        safe_relative(plugin_entry)
        requirement=plugin.get("requires-luma")
        if requirement is not None:
            if not isinstance(requirement,str) or not requirement.strip():
                raise LPMError("plugin.requires-luma must be a non-empty version constraint")
            satisfies(__version__,requirement)
        for field in ("permissions","capabilities"):
            if field in plugin:
                values=plugin[field]
                if not isinstance(values,list) or len(values)>32:
                    raise LPMError(f"plugin.{field} must be an array containing at most 32 identifiers")
                if any(not isinstance(x,str) or not re.fullmatch(r"[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*",x) or len(x)>80 for x in values):
                    raise LPMError(f"plugin.{field} entries must be non-empty lowercase identifiers")
                if len(values)!=len(set(values)):
                    raise LPMError(f"plugin.{field} must not contain duplicates")
    if package:
        if "description" in project and (not isinstance(project["description"],str) or len(project["description"]) > 500):
            raise LPMError("project.description must be a string of at most 500 characters")
        for field in ("authors","keywords"):
            if field in project and (not isinstance(project[field],list) or any(not isinstance(x,str) or len(x)>80 for x in project[field])):
                raise LPMError(f"project.{field} must be an array of short strings")
        category=project.get("category","utilities")
        if category not in {"web-development","databases","networking","graphics","game-development","desktop-applications","ai-machine-learning","automation","developer-tools","file-processing","utilities"}:
            raise LPMError(f"Unknown package category '{category}'")
        entry = project.get("entry-point", "src/main.luma")
        if not isinstance(entry,str): raise LPMError("project.entry-point must be a path string")
        safe_relative(entry)
    return name, version

def safe_relative(value: str) -> PurePosixPath:
    p=PurePosixPath(value.replace("\\","/"))
    if p.is_absolute() or not p.parts or any(x in ("..","") for x in p.parts) or (p.parts and ":" in p.parts[0]):
        raise LPMError(f"Unsafe package path: {value}")
    return p

def toml_quote(value: str) -> str:
    return json.dumps(str(value), ensure_ascii=False)

def dump_manifest(data: dict[str, Any]) -> str:
    p=data.get("project",{})
    lines=["[project]"]
    for key in ("name","version","description","entry-point","requires-luma","license","category","repository","documentation","release-notes"):
        if key in p: lines.append(f"{toml_key(key)} = {toml_quote(str(p[key]))}")
    for key in ("authors","keywords"):
        if key in p:
            values=p[key] if isinstance(p[key],list) else [p[key]]
            lines.append(f"{toml_key(key)} = {json.dumps([str(x) for x in values], ensure_ascii=False)}")
    for section in ("dependencies","dev-dependencies","registries"):
        table=data.get(section,{})
        if table:
            lines.extend(["",f"[{section}]"])
            for key,val in sorted(table.items()): lines.append(f"{toml_key(key)} = {toml_quote(str(val))}")
    if data.get("registry"):
        lines.extend(["","[registry]",f"url = {toml_quote(data['registry']['url'])}"])
    plugin=data.get("plugin",{})
    if plugin:
        lines.extend(["","[plugin]"])
        for key in ("api-version","kind","entry-point","requires-luma"):
            if key in plugin: lines.append(f"{toml_key(key)} = {toml_quote(str(plugin[key]))}")
        for key in ("permissions","capabilities"):
            if key in plugin: lines.append(f"{toml_key(key)} = {json.dumps(plugin[key], ensure_ascii=False)}")
    return "\n".join(lines)+"\n"

def toml_key(key: str) -> str:
    return key if re.fullmatch(r"[A-Za-z0-9_-]+",key) else toml_quote(key)

def dump_lock(packages: dict[str,dict[str,Any]], registry: str, root: Path) -> str:
    lines=['lock-version = 1',f'registry = {toml_quote(registry)}',f'project = {toml_quote(root.name)}',""]
    for name in sorted(packages):
        p=packages[name]
        lines += ["[[package]]",f"name = {toml_quote(name)}",f'version = {toml_quote(p["version"])}',
                  f'source = {toml_quote(p["source"])}',f'sha256 = {toml_quote(p["sha256"])}']
        deps=p.get("dependencies",{})
        if deps:
            lines.append("dependencies = { "+", ".join(f"{toml_key(k)} = {toml_quote(v)}" for k,v in sorted(deps.items()))+" }")
        lines.append("")
    return "\n".join(lines)

def load_lock(path: Path) -> dict[str,dict[str,Any]]:
    if not path.exists(): return {}
    try:
        data=tomllib.loads(path.read_text(encoding="utf-8"))
        if data.get("lock-version") != 1: raise LPMError("Unsupported luma.lock format version")
        result={}
        for p in data.get("package",[]):
            name=p["name"];parse_version(p["version"])
            if name in result: raise LPMError(f"Duplicate package '{name}' in lockfile")
            if not re.fullmatch(r"[0-9a-f]{64}",p["sha256"]): raise LPMError(f"Invalid hash for locked package '{name}'")
            result[name]=p
        return result
    except (OSError,KeyError,ValueError,tomllib.TOMLDecodeError) as exc:
        if isinstance(exc,LPMError): raise
        raise LPMError(f"Invalid lockfile: {exc}")

class Registry:
    def __init__(self, url: str, token: str|None=None, timeout: int=20):
        self.url=url.rstrip("/")+"/";self.token=token;self.timeout=timeout
        parsed=urllib.parse.urlparse(self.url)
        if parsed.scheme not in ("https","http","file"): raise LPMError("Registry URL must use https, http, or file")
        if parsed.scheme=="http" and parsed.hostname not in ("localhost","127.0.0.1","::1"):
            raise LPMError("Insecure HTTP registries are only allowed on localhost")

    @property
    def local(self): return urllib.parse.urlparse(self.url).scheme=="file"

    def _local_root(self) -> Path:
        parsed=urllib.parse.urlparse(self.url)
        if parsed.netloc not in ("", "localhost"):
            raise LPMError("File registries must use a local filesystem path")
        return Path(urllib.request.url2pathname(parsed.path)).resolve()

    def _read(self, relative: str) -> bytes:
        path=safe_relative(relative)
        if self.local:
            base=self._local_root()
            target=(base/Path(*path.parts)).resolve()
            try: target.relative_to(base)
            except ValueError: raise LPMError("Registry path escapes its root")
            try:
                if target.stat().st_size > MAX_ARCHIVE_BYTES:
                    raise LPMError("Registry resource exceeds the 50 MiB download limit")
                return target.read_bytes()
            except LPMError:
                raise
            except OSError as exc: raise LPMError(f"Registry resource unavailable: {relative}: {exc}")
        req=urllib.request.Request(urllib.parse.urljoin(self.url,str(path)))
        if self.token: req.add_header("Authorization","Bearer "+self.token)
        try:
            with urllib.request.urlopen(req,timeout=self.timeout) as response:
                data = response.read(MAX_ARCHIVE_BYTES + 1)
                if len(data) > MAX_ARCHIVE_BYTES:
                    raise LPMError("Registry resource exceeds the 50 MiB download limit")
                return data
        except urllib.error.HTTPError as exc: raise LPMError(f"Registry returned HTTP {exc.code} for {relative}")
        except (urllib.error.URLError,TimeoutError) as exc: raise LPMError(f"Cannot reach registry: {exc}")

    def _write_local(self, relative: str, data: bytes):
        path=safe_relative(relative);base=self._local_root()
        target=(base/Path(*path.parts)).resolve()
        try:target.relative_to(base)
        except ValueError:raise LPMError("Registry path escapes its root")
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:f.write(data)

    def index(self,name: str) -> dict[str,Any]:
        if not NAME_RE.fullmatch(name): raise LPMError(f"Invalid package name '{name}'")
        try: data=json.loads(self._read(f"index/{name}.json"))
        except LPMError as exc:
            if "unavailable" in str(exc) or "HTTP 404" in str(exc): raise LPMError(f"Package '{name}' was not found in registry")
            raise
        if data.get("name")!=name or not isinstance(data.get("versions"),list): raise LPMError(f"Registry returned invalid metadata for '{name}'")
        for item in data["versions"]:
            parse_version(item.get("version",""))
            if not isinstance(item.get("sha256"),str) or not re.fullmatch(r"[0-9a-f]{64}",item["sha256"]): raise LPMError(f"Invalid registry hash for '{name}'")
            if not isinstance(item.get("archive"),str): raise LPMError(f"Invalid archive location for '{name}'")
            safe_relative(item["archive"])
        return data

    def download(self, archive: str) -> bytes: return self._read(archive)

    def search(self, query: str) -> list[dict[str,Any]]:
        if self.local:
            base=self._local_root()/"index"
            if not base.exists(): return []
            result=[]
            for path in sorted(base.glob("*.json")):
                try:
                    data=json.loads(path.read_text(encoding="utf-8"))
                    haystack=" ".join([data.get("name",""),data.get("description",""),data.get("category","")," ".join(data.get("keywords",[]))])
                    if query.lower() in haystack.lower(): result.append(data)
                except (OSError,json.JSONDecodeError): continue
            return result
        data=json.loads(self._read("index/search.json?query="+urllib.parse.quote(query)))
        if not isinstance(data,list): raise LPMError("Registry returned invalid search results")
        return data

    def _api_json(self, path: str) -> dict[str,Any]:
        req=urllib.request.Request(urllib.parse.urljoin(self.url,path))
        if self.token: req.add_header("Authorization","Bearer "+self.token)
        try:
            with urllib.request.urlopen(req,timeout=self.timeout) as response:
                return json.loads(response.read(1024 * 1024).decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise LPMError(f"Registry returned HTTP {exc.code} for {path}")
        except (urllib.error.URLError,TimeoutError) as exc:
            raise LPMError(f"Cannot reach registry: {exc}")
        except (UnicodeDecodeError,json.JSONDecodeError) as exc:
            raise LPMError(f"Registry returned invalid JSON: {exc}")

    def whoami(self) -> str:
        if not self.token: raise LPMError("Not logged in. Run 'lpm login'.")
        data=self._api_json("api/v1/whoami")
        if not isinstance(data.get("username"),str): raise LPMError("Registry returned invalid identity")
        return data["username"]

    def owners(self, name: str) -> list[str]:
        if not NAME_RE.fullmatch(name): raise LPMError(f"Invalid package name '{name}'")
        data=self._api_json("api/v1/owners?package="+urllib.parse.quote(name))
        return data.get("owners",[])

    def publish(self, metadata: dict[str,Any], archive: bytes):
        name=metadata["name"];version=metadata["version"]
        if self.local:
            index_path=f"index/{name}.json"
            try: index=json.loads(self._read(index_path))
            except LPMError: index={"name":name,"description":metadata.get("description",""),"versions":[]}
            if any(x.get("version")==version for x in index["versions"]): raise LPMError(f"{name}@{version} already exists; published versions are immutable")
            archive_path=f"packages/{name}/{version}.tar.gz"
            self._write_local(archive_path,archive)
            index["versions"].append({"version":version,"archive":archive_path,"sha256":hashlib.sha256(archive).hexdigest(),"dependencies":metadata.get("dependencies",{})})
            index["versions"].sort(key=lambda x:parse_version(x["version"]),reverse=True)
            index["description"]=metadata.get("description","")
            index["category"]=metadata.get("category","utilities")
            index["keywords"]=metadata.get("keywords",[])
            index["repository"]=metadata.get("repository")
            index["documentation"]=metadata.get("documentation")
            index["plugin"]=metadata.get("plugin")
            target=self._local_root()/index_path
            target.parent.mkdir(parents=True,exist_ok=True)
            temp=target.with_suffix(".tmp")
            temp.write_text(json.dumps(index,indent=2),encoding="utf-8");temp.replace(target)
            return
        if not self.token: raise LPMError("Publishing requires LUMA_REGISTRY_TOKEN; credentials are never read from luma.toml")
        body=json.dumps({"metadata":metadata,"archive_base64":base64.b64encode(archive).decode("ascii")}).encode()
        req=urllib.request.Request(urllib.parse.urljoin(self.url,"api/v1/publish"),data=body,method="POST",
            headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req,timeout=self.timeout) as response:
                if response.status not in (200,201): raise LPMError(f"Registry rejected publish (HTTP {response.status})")
        except urllib.error.HTTPError as exc: raise LPMError(f"Registry rejected publish (HTTP {exc.code})")
        except urllib.error.URLError as exc: raise LPMError(f"Cannot publish to registry: {exc}")

def credentials_path() -> Path:
    if os.name == "nt":
        base=Path(os.environ.get("APPDATA",Path.home()/"AppData"/"Roaming"))
        return base/"LUMA"/"credentials.json"
    base=Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))
    return base/"luma"/"credentials.json"

def read_credentials() -> dict[str,str]:
    path=credentials_path()
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data,dict) else {}
    except FileNotFoundError: return {}
    except (OSError,json.JSONDecodeError): return {}

def save_credential(registry: str, token: str|None):
    path=credentials_path()
    data=read_credentials()
    key=registry.rstrip("/")+"/"
    if token: data[key]=token
    else: data.pop(key,None)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,indent=2),encoding="utf-8")
    try: os.chmod(temp,0o600)
    except OSError: pass
    temp.replace(path)
    try: os.chmod(path,0o600)
    except OSError: pass

class PackageManager:
    def __init__(self, root: Path|None=None, output=print):
        self.root=(root or Path.cwd()).resolve();self.output=output
        self.manifest_path=self.root/"luma.toml";self.lock_path=self.root/"luma.lock"
        self.store=self.root/".luma"/"packages"
        self.data=read_toml(self.manifest_path) if self.manifest_path.exists() else None
        self.registry_url=os.environ.get("LUMA_REGISTRY") or ((self.data or {}).get("registry",{}).get("url")) or DEFAULT_REGISTRY
        token=os.environ.get("LUMA_REGISTRY_TOKEN") or read_credentials().get(self.registry_url.rstrip("/")+"/")
        self.registry=Registry(self.registry_url,token)

    def require_project(self):
        if self.data is None: raise LPMError("No luma.toml found. Run 'lpm init' first.")
        validate_manifest(self.data)
        requirement=self.data.get("project",{}).get("requires-luma")
        if requirement and not satisfies(__version__,requirement):
            raise LPMError(f"This project requires LUMA {requirement}; installed runtime is {__version__}")

    def init(self,name: str|None=None):
        if self.manifest_path.exists(): raise LPMError("luma.toml already exists; refusing to overwrite it")
        project=name or self.root.name.lower().replace(" ","-")
        if not NAME_RE.fullmatch(project): raise LPMError(f"Invalid project name '{project}'")
        data={"project":{"name":project,"version":"0.1.0","description":"","entry-point":"src/main.luma","requires-luma":f">={__version__}","authors":[],"license":"MIT","category":"utilities","keywords":[]}}
        self.manifest_path.write_text(dump_manifest(data),encoding="utf-8")
        scaffold={
            "src/main.luma": 'function main()\n    say "Hello from LUMA"\nend\n\nmain()\n',
            "README.md": f"# {project}\n\nA LUMA package. Add a description, usage examples and API documentation here.\n",
            "LICENSE": "MIT License\n\nCopyright (c) LUMA package authors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files, to deal in the Software without restriction, subject to the conditions of the MIT License.\n",
            "examples/README.md": "# Examples\n\nAdd runnable LUMA examples here.\n",
            "tests/README.md": "# Tests\n\nAdd package tests here. Run them with your project's chosen test workflow.\n",
            "docs/README.md": "# Package documentation\n\nDocument the public API and compatibility guarantees here.\n"
        }
        for relative,content in scaffold.items():
            target=self.root/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists(): target.write_text(content,encoding="utf-8")
        self.output(f"Created LUMA package {project} in {self.root}")

    def _resolve(self, dependencies: dict[str,str], locked: dict[str,dict[str,Any]]|None=None) -> dict[str,dict[str,Any]]:
        chosen:dict[str,dict[str,Any]]={}
        graph:dict[str,dict[str,str]]={}
        indices:dict[str,dict[str,Any]]={}
        def visit(name: str, constraint: str, stack: tuple[str,...]):
            if name in stack: raise LPMError("Dependency cycle detected: "+" -> ".join(stack+(name,)))
            if name in chosen:
                if not satisfies(chosen[name]["version"],constraint):
                    raise LPMError(f"Version conflict for '{name}': {chosen[name]['version']} does not satisfy {constraint}")
                return
            if locked is not None and name in locked:
                pin=locked[name]
                if not satisfies(pin["version"],constraint):
                    raise LPMError(f"Locked version {pin['version']} of '{name}' does not satisfy {constraint}; run 'lpm update'")
                if pin.get("source") != self.registry.url:
                    raise LPMError(f"Locked source for '{name}' differs from the configured registry; run 'lpm update' to change registries")
                deps=pin.get("dependencies",{})
                chosen[name]={"version":pin["version"],"source":pin["source"],"sha256":pin["sha256"],"dependencies":deps,"archive":f"packages/{name}/{pin['version']}.tar.gz"}
                graph[name]=dict(deps)
                for dep,req in sorted(deps.items()): visit(dep,req,stack+(name,))
                return
            if name not in indices: indices[name]=self.registry.index(name)
            versions=indices[name]["versions"]
            candidates=sorted((v for v in versions if satisfies(v["version"],constraint)),key=lambda x:parse_version(x["version"]),reverse=True)
            if not candidates: raise LPMError(f"No version of '{name}' satisfies '{constraint}'")
            last_error=None
            for candidate in candidates:
                snapshot=dict(chosen); graph_snapshot={k:dict(v) for k,v in graph.items()}
                deps=candidate.get("dependencies",{})
                if not isinstance(deps,dict): raise LPMError(f"Invalid dependency metadata for '{name}@{candidate['version']}'")
                chosen[name]={"version":candidate["version"],"source":self.registry.url,"sha256":candidate["sha256"],"dependencies":deps,"archive":candidate["archive"]}
                graph[name]={}
                try:
                    for dep,req in sorted(deps.items()):
                        if not NAME_RE.fullmatch(dep) or not isinstance(req,str): raise LPMError(f"Invalid dependency declaration in {name}@{candidate['version']}")
                        graph[name][dep]=req
                        visit(dep,req,stack+(name,))
                    return
                except LPMError as exc:
                    last_error=exc;chosen.clear();chosen.update(snapshot);graph.clear();graph.update(graph_snapshot)
            raise last_error or LPMError(f"Cannot resolve '{name}'")
        for name, constraint in sorted(dependencies.items()): visit(name,constraint,())
        for name,info in chosen.items(): info["dependencies"]=graph.get(name,{})
        return chosen

    def _install_one(self,name: str,info: dict[str,Any]):
        cache=self.root/".luma"/"cache"/f"{name}-{info['version']}.tar.gz"
        if cache.is_file():
            if cache.stat().st_size > MAX_ARCHIVE_BYTES:
                raise LPMError(f"Cached package archive for {name} exceeds the 50 MiB download limit")
            archive=cache.read_bytes()
        else:
            archive=self.registry.download(info["archive"])
        if len(archive) > MAX_ARCHIVE_BYTES: raise LPMError(f"Package archive for {name} exceeds the 50 MiB download limit")
        digest=hashlib.sha256(archive).hexdigest()
        if digest!=info["sha256"]: raise LPMError(f"Integrity verification failed for {name}@{info['version']}")
        cache.parent.mkdir(parents=True,exist_ok=True)
        if not cache.exists(): cache.write_bytes(archive)
        target=self.store/name/info["version"]
        if target.exists():
            self._validate_installed(target,name,info["version"])
            return
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="lpm-") as tmp:
            temp=Path(tmp)/"unpacked";temp.mkdir()
            try:
                with tarfile.open(fileobj=__import__("io").BytesIO(archive),mode="r:gz") as tar:
                    members=tar.getmembers()
                    if not members: raise LPMError(f"Package archive for {name} is empty")
                    if len(members) > 10_000:
                        raise LPMError(f"Package archive for {name} contains more than 10,000 entries")
                    total_size=0
                    seen_paths=set()
                    for member in members:
                        total_size += member.size
                        if total_size > 200 * 1024 * 1024: raise LPMError(f"Expanded package {name} exceeds the 200 MiB extraction limit")
                        rel=safe_relative(member.name)
                        normalized=rel.as_posix().rstrip("/")
                        if normalized in seen_paths:
                            raise LPMError(f"Duplicate archive path in {name}: {member.name}")
                        seen_paths.add(normalized)
                        if member.issym() or member.islnk() or not (member.isfile() or member.isdir()):
                            raise LPMError(f"Unsafe archive entry in {name}: {member.name}")
                        dest=(temp/Path(*rel.parts)).resolve()
                        try:dest.relative_to(temp.resolve())
                        except ValueError:raise LPMError(f"Archive path escapes extraction directory: {member.name}")
                    for member in members:
                        rel=safe_relative(member.name);dest=temp/Path(*rel.parts)
                        if member.isdir(): dest.mkdir(parents=True,exist_ok=True)
                        else:
                            dest.parent.mkdir(parents=True,exist_ok=True)
                            stream=tar.extractfile(member)
                            if stream is None: raise LPMError(f"Cannot extract archive entry {member.name}")
                            with dest.open("xb") as f: shutil.copyfileobj(stream,f)
                manifest=temp/"luma.toml"
                data=read_toml(manifest)
                actual_name,actual_version=validate_manifest(data,package=True)
                if actual_name!=name or actual_version!=info["version"]: raise LPMError(f"Archive manifest does not match registry identity for {name}@{info['version']}")
                if data.get("dependencies",{}) != info.get("dependencies",{}): raise LPMError(f"Archive dependencies do not match registry metadata for {name}@{info['version']}")
                requirement=data.get("project",{}).get("requires-luma")
                if requirement and not satisfies(__version__,requirement): raise LPMError(f"Package {name}@{info['version']} requires LUMA {requirement}; installed runtime is {__version__}")
                entry=safe_relative(data.get("project",{}).get("entry-point","src/main.luma"))
                if not (temp/Path(*entry.parts)).is_file(): raise LPMError(f"Package {name} is missing entry point {entry}")
                plugin=data.get("plugin")
                if plugin:
                    plugin_entry=safe_relative(plugin["entry-point"])
                    if not (temp/Path(*plugin_entry.parts)).is_file():
                        raise LPMError(f"Package {name} is missing plugin entry point {plugin_entry}")
                    plugin_requirement=plugin.get("requires-luma")
                    if plugin_requirement and not satisfies(__version__,plugin_requirement):
                        raise LPMError(f"Plugin package {name}@{info['version']} requires LUMA {plugin_requirement}; installed runtime is {__version__}")
                shutil.move(str(temp),str(target))
            except (tarfile.TarError,OSError) as exc:
                if isinstance(exc,LPMError): raise
                raise LPMError(f"Cannot install {name}@{info['version']}: {exc}")

    def _validate_installed(self,path: Path,name: str,version: str):
        data=read_toml(path/"luma.toml");actual,ver=validate_manifest(data,package=True)
        if (actual,ver)!=(name,version): raise LPMError(f"Installed package metadata mismatch at {path}")

    def install(self,names: list[str], update: bool=False):
        self.require_project()
        deps=self.data.setdefault("dependencies",{})
        dev_deps=self.data.setdefault("dev-dependencies",{})
        requested={}
        for spec in names:
            if not NAME_RE.fullmatch(spec): raise LPMError(f"Invalid package name '{spec}'")
            requested[spec]="*"
        if not names:
            requested.update(deps);requested.update(dev_deps)
        combined=dict(deps);combined.update(dev_deps);combined.update(requested)
        old_lock=load_lock(self.lock_path)
        locked=None if update else old_lock
        resolved=self._resolve(combined,locked)
        for name,info in sorted(resolved.items()):
            self.output(f"Installing {name}@{info['version']}...")
            self._install_one(name,info)
        if names:
            for name in names:
                dev_deps.pop(name,None)
                deps[name]=requested[name]
        self.manifest_path.write_text(dump_manifest(self.data),encoding="utf-8")
        self.lock_path.write_text(dump_lock(resolved,self.registry.url,self.root),encoding="utf-8")
        self.output(f"Resolved {len(resolved)} package(s); lockfile updated.")

    def uninstall(self,names: list[str]):
        self.require_project()
        deps=self.data.setdefault("dependencies",{})
        dev_deps=self.data.setdefault("dev-dependencies",{})
        for name in names:
            if name in deps: del deps[name]
            elif name in dev_deps: del dev_deps[name]
            else: raise LPMError(f"'{name}' is not a direct project or development dependency")
        combined=dict(deps);combined.update(dev_deps)
        resolved=self._resolve(combined,load_lock(self.lock_path)) if combined else {}
        keep=set(resolved)
        for name in list(self.store.iterdir()) if self.store.exists() else []:
            if name.is_dir() and name.name not in keep: shutil.rmtree(name)
        self.manifest_path.write_text(dump_manifest(self.data),encoding="utf-8")
        self.lock_path.write_text(dump_lock(resolved,self.registry.url,self.root),encoding="utf-8")
        self.output("Removed "+", ".join(names)+"; dependency graph refreshed.")

    def list(self):
        self.require_project()
        lock=load_lock(self.lock_path)
        if not lock: self.output("No packages installed.");return
        for name in sorted(lock):
            p=lock[name];self.output(f"{name} {p['version']}")
            for dep,req in sorted(p.get("dependencies",{}).items()): self.output(f"  └─ {dep} ({req})")

    def plugins(self) -> list[dict[str,Any]]:
        """List installed plugin packages without importing or executing their entry points."""
        self.require_project()
        found=[]
        if not self.store.is_dir():
            self.output("No installed plugins.")
            return found
        store_root=self.store.resolve()
        for package_dir in sorted(self.store.iterdir(),key=lambda p:p.name):
            if package_dir.is_symlink() or not package_dir.is_dir() or not NAME_RE.fullmatch(package_dir.name):
                continue
            for version_dir in sorted(package_dir.iterdir(),key=lambda p:p.name):
                if version_dir.is_symlink() or not version_dir.is_dir():
                    continue
                manifest_path=version_dir/"luma.toml"
                if manifest_path.is_symlink() or not manifest_path.is_file():
                    continue
                try:
                    if not version_dir.resolve().is_relative_to(store_root):
                        raise LPMError("Installed package directory escapes the package store")
                    data=read_toml(manifest_path)
                    name,version=validate_manifest(data,package=True)
                    if name != package_dir.name or version != version_dir.name:
                        raise LPMError("Installed package directory does not match manifest identity")
                    package_entry=safe_relative(data.get("project",{}).get("entry-point","src/main.luma"))
                    package_entry_path=version_dir/Path(*package_entry.parts)
                    if (package_entry_path.is_symlink() or not package_entry_path.is_file() or
                            not package_entry_path.resolve().is_relative_to(version_dir.resolve())):
                        raise LPMError(f"Package entry point is missing or unsafe: {package_entry}")
                    plugin=data.get("plugin")
                    if not plugin:
                        continue
                    entry=safe_relative(plugin["entry-point"])
                    entry_path=version_dir/Path(*entry.parts)
                    if (entry_path.is_symlink() or not entry_path.is_file() or
                            not entry_path.resolve().is_relative_to(version_dir.resolve())):
                        raise LPMError(f"Plugin entry point is missing or unsafe: {entry}")
                    found.append({
                        "name":name,
                        "version":version,
                        "api_version":plugin["api-version"],
                        "kind":plugin["kind"],
                        "entry_point":entry.as_posix(),
                        "permissions":list(plugin.get("permissions",[])),
                        "capabilities":list(plugin.get("capabilities",[])),
                        "status":"validated; not loaded"
                    })
                except (LPMError,OSError) as exc:
                    self.output(f"{package_dir.name}@{version_dir.name}: invalid plugin package ({exc})")
        if not found:
            self.output("No installed plugins.")
            return found
        self.output("Installed LUMA plugins (not loaded):")
        for plugin in found:
            self.output(f"{plugin['name']} {plugin['version']} [{plugin['kind']}] — {plugin['status']}")
            self.output(f"  entry: {plugin['entry_point']}")
            if plugin["permissions"]:
                self.output("  requested permissions: "+", ".join(plugin["permissions"]))
            if plugin["capabilities"]:
                self.output("  declared capabilities: "+", ".join(plugin["capabilities"]))
        return found

    def info(self,name: str):
        data=self.registry.index(name)
        self.output(f"{name}: {data.get('description','No description')}")
        for v in sorted(data["versions"],key=lambda x:parse_version(x["version"]),reverse=True):
            self.output(f"  {v['version']}  sha256:{v['sha256'][:12]}  dependencies:{len(v.get('dependencies',{}))}")

    def search(self,query: str):
        results=self.registry.search(query)
        if not results: self.output(f"No packages found for '{query}'.");return
        for item in results:self.output(f"{item.get('name','?')} — {item.get('description','No description')}")

    def login(self):
        token=getpass.getpass("LUMA registry token: ").strip()
        if len(token)<24: raise LPMError("Token is too short")
        previous=self.registry.token
        self.registry.token=token
        try: username=self.registry.whoami()
        except Exception:
            self.registry.token=previous
            raise
        save_credential(self.registry_url,token)
        self.output(f"Logged in to {self.registry_url} as {username}.")

    def logout(self):
        save_credential(self.registry_url,None)
        self.registry.token=None
        self.output(f"Logged out of {self.registry_url}.")

    def whoami(self):
        self.output(self.registry.whoami())

    def owner(self, name: str|None=None):
        if name:
            owners=self.registry.owners(name)
            if not owners: raise LPMError(f"No owners found for '{name}'")
            self.output(f"Owners of {name}: "+", ".join(owners))
        else:
            self.output("Publisher: "+self.registry.whoami())

    def publish(self):
        self.require_project()
        name,version=validate_manifest(self.data,package=True)
        entry=safe_relative(self.data.get("project",{}).get("entry-point","src/main.luma"))
        if not (self.root/Path(*entry.parts)).is_file(): raise LPMError(f"Entry point does not exist: {entry}")
        plugin=self.data.get("plugin")
        if plugin:
            plugin_entry=safe_relative(plugin["entry-point"])
            if not (self.root/Path(*plugin_entry.parts)).is_file():
                raise LPMError(f"Plugin entry point does not exist: {plugin_entry}")
        project=self.data["project"]
        metadata={"name":name,"version":version,"description":project.get("description",""),
                  "dependencies":self.data.get("dependencies",{}),"category":project.get("category","utilities"),
                  "keywords":project.get("keywords",[]),"repository":project.get("repository"),
                  "documentation":project.get("documentation"),"release_notes":project.get("release-notes",""),
                  "plugin":self.data.get("plugin")}
        archive=create_archive(self.root)
        digest=hashlib.sha256(archive).hexdigest()
        self.registry.publish(metadata,archive)
        self.output(f"Published {name}@{version} (sha256:{digest}).")

def create_archive(root: Path) -> bytes:
    import io
    buf=io.BytesIO()
    excluded={".git",".luma",".venv","__pycache__","dist","build"}
    with tarfile.open(fileobj=buf,mode="w:gz") as tar:
        for path in sorted(root.rglob("*")):
            rel=path.relative_to(root)
            if any(part in excluded for part in rel.parts): continue
            if path.is_symlink(): raise LPMError(f"Refusing to publish symlink: {rel}")
            if path.is_file():
                safe_relative(rel.as_posix())
                tar.add(path,arcname=rel.as_posix(),recursive=False)
                if buf.tell() > MAX_ARCHIVE_BYTES:
                    raise LPMError("Package archive exceeds the 50 MiB publishing limit")
    return buf.getvalue()

def main(argv: list[str]|None=None) -> int:
    parser=argparse.ArgumentParser(prog="lpm",description="LPM — LUMA Package Manager")
    sub=parser.add_subparsers(dest="command")
    p=sub.add_parser("init");p.add_argument("name",nargs="?")
    p=sub.add_parser("install");p.add_argument("packages",nargs="*")
    p=sub.add_parser("uninstall");p.add_argument("packages",nargs="+")
    sub.add_parser("update");sub.add_parser("list")
    p=sub.add_parser("search");p.add_argument("query")
    p=sub.add_parser("info");p.add_argument("package")
    sub.add_parser("publish");sub.add_parser("login");sub.add_parser("logout");sub.add_parser("whoami")
    sub.add_parser("plugins",help="list installed plugin packages without loading them")
    p=sub.add_parser("owner");p.add_argument("package",nargs="?")
    sub.add_parser("version");sub.add_parser("help")
    args=parser.parse_args(argv)
    if args.command in (None,): parser.print_help();return 0
    if args.command=="version":print(f"LPM {__version__}");return 0
    if args.command=="help":parser.print_help();return 0
    try:
        manager=PackageManager()
        if args.command=="init":manager.init(args.name)
        elif args.command=="install":manager.install(args.packages)
        elif args.command=="uninstall":manager.uninstall(args.packages)
        elif args.command=="update":manager.install([],update=True)
        elif args.command=="list":manager.list()
        elif args.command=="plugins":manager.plugins()
        elif args.command=="search":manager.search(args.query)
        elif args.command=="info":manager.info(args.package)
        elif args.command=="publish":manager.publish()
        elif args.command=="login":manager.login()
        elif args.command=="logout":manager.logout()
        elif args.command=="whoami":manager.whoami()
        elif args.command=="owner":manager.owner(args.package)
        return 0
    except (LPMError,OSError,ValueError) as exc:
        print(f"lpm: error: {exc}",file=sys.stderr);return 1

if __name__=="__main__": raise SystemExit(main())
