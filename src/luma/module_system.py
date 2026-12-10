from __future__ import annotations
from pathlib import Path
try:
    import tomllib
except ImportError:
    import tomli as tomllib
from .lexer import lex
from .parser import parse
from .stdlib import build_std

class ModuleLoader:
    def __init__(self,root,output,input_fn):
        self.root=Path(root).resolve();self.output=output;self.input_fn=input_fn;self.cache={};self.loading=[];self.std_modules=None;self.std_namespace=None
        self.package_versions={}
        lock=self.root/"luma.lock"
        if lock.is_file():
            try:
                data=tomllib.loads(lock.read_text(encoding="utf-8"))
                self.package_versions={p["name"]:p["version"] for p in data.get("package",[])}
            except (OSError,ValueError,KeyError):
                self.package_versions={}
    def _stdlib(self,requester):
        if self.std_modules is None:
            self.std_modules=build_std(requester,self.root)
            self.std_namespace={name[4:]:module for name,module in self.std_modules.items()}
        return self.std_namespace
    def _project_module(self,name):
        parts=name.split(".")
        if any(not p.isidentifier() for p in parts):return None
        candidate=self.root.joinpath(*parts).with_suffix(".luma").resolve()
        try:candidate.relative_to(self.root)
        except ValueError:return None
        return candidate if candidate.is_file() else None
    def _package_module(self,name):
        parts=name.split(".")
        if not parts or any(not p.isidentifier() for p in parts):return None
        package=parts[0]
        version=self.package_versions.get(package)
        package_root=self.root/".luma"/"packages"/package
        if version is None:
            if not package_root.is_dir():return None
            versions=sorted((p.name for p in package_root.iterdir() if p.is_dir()),reverse=True)
            if not versions:return None
            version=versions[0]
        installed=(package_root/version).resolve()
        try:installed.relative_to((self.root/".luma"/"packages").resolve())
        except ValueError:return None
        root=(installed/"src").resolve()
        suffix=parts[1:]
        if suffix:
            candidate=root.joinpath(*suffix).with_suffix(".luma").resolve()
            boundary=root
        else:
            try:
                data=tomllib.loads((installed/"luma.toml").read_text(encoding="utf-8"))
                entry=data.get("project",{}).get("entry-point","src/main.luma")
                candidate=(installed/entry).resolve()
            except (OSError,ValueError,TypeError):
                return None
            boundary=installed
        try:candidate.relative_to(boundary)
        except ValueError:return None
        return candidate if candidate.is_file() else None
    def import_module(self,name,node,requester):
        if name=="std":return self._stdlib(requester)
        if name.startswith("std."):
            self._stdlib(requester)
            if name not in self.std_modules:requester.error(f"Unknown standard-library module '{name}'",node)
            return self.std_modules[name]
        candidate=self._project_module(name) or self._package_module(name)
        if candidate is None:requester.error(f"Module '{name}' not found in the project or installed LPM packages",node)
        if candidate in self.loading:requester.error("Circular import detected: "+" -> ".join(str(p) for p in self.loading+[candidate]),node)
        if candidate in self.cache:return self.cache[candidate]
        self.loading.append(candidate)
        try:
            source=candidate.read_text(encoding="utf-8")
            program=parse(lex(source,str(candidate)),source,str(candidate))
            from .interpreter import Interpreter
            child=Interpreter(self.output,self.input_fn,source=source,filename=str(candidate),module_loader=self)
            child.run(program)
            if not child.exports:requester.error(f"Module '{name}' exports nothing; use 'export' declarations",node)
            self.cache[candidate]=child.exports
            return child.exports
        except OSError as exc:requester.error(f"Cannot load module '{name}': {exc}",node)
        finally:self.loading.pop()
