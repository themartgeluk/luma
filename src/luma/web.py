from __future__ import annotations
import argparse, datetime, email.utils, hashlib, html, json, mimetypes, os, re, secrets, shutil, sqlite3, threading, time, urllib.parse
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from .runtime import LumaFunction, NativeFunction
from .errors import LumaError

MAX_BODY = 1_048_576
MAX_REQUEST_FIELDS = 1000
MAX_REQUEST_TARGET = 16_384
MAX_REQUEST_PATH = 8_192
MAX_COOKIE_HEADER = 8192
MAX_COOKIE_COUNT = 100
MAX_SET_COOKIE_HEADERS = 20
MAX_SET_COOKIE_BYTES = 16_384
COOKIE_NAME = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$")


def _cookie_header(name, value, options=None, delete=False):
    if not isinstance(name, str) or not COOKIE_NAME.fullmatch(name) or len(name) > 256:
        raise ValueError("cookie name is invalid")
    if not isinstance(value, str) or len(value) > 3800:
        raise ValueError("cookie value must be text no longer than 3800 characters")
    for char in value:
        code = ord(char)
        if not (code == 0x21 or 0x23 <= code <= 0x2b or 0x2d <= code <= 0x3a or 0x3c <= code <= 0x5b or 0x5d <= code <= 0x7e):
            raise ValueError("cookie value contains characters that must be encoded")
    if options is None:
        options = {}
    if not isinstance(options, dict):
        raise ValueError("cookie options must be an object")
    allowed = {"path", "domain", "max_age", "expires", "http_only", "secure", "same_site"}
    unknown = set(options) - allowed
    if unknown:
        raise ValueError("unknown cookie option(s): " + ", ".join(sorted(map(str, unknown))))
    path = options.get("path", "/")
    if not isinstance(path, str) or not path.startswith("/") or len(path) > 1024:
        raise ValueError("cookie path must be a local absolute path no longer than 1024 characters")
    if any(ord(char) < 0x20 or ord(char) > 0x7e or char == ";" for char in path):
        raise ValueError("cookie path contains invalid characters")
    domain = options.get("domain")
    if domain is not None:
        if not isinstance(domain, str) or len(domain) > 253:
            raise ValueError("cookie domain is invalid")
        labels = domain.split(".")
        if not all(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", label) for label in labels):
            raise ValueError("cookie domain is invalid")
        domain = domain.lower()
    secure = options.get("secure", False)
    http_only = options.get("http_only", False)
    if not isinstance(secure, bool) or not isinstance(http_only, bool):
        raise ValueError("cookie secure and http_only options must be booleans")
    same_site = options.get("same_site")
    if same_site is not None:
        if not isinstance(same_site, str) or same_site.lower() not in {"strict", "lax", "none"}:
            raise ValueError("cookie same_site must be Strict, Lax, or None")
        same_site = {"strict": "Strict", "lax": "Lax", "none": "None"}[same_site.lower()]
    if same_site == "None" and not secure:
        raise ValueError("SameSite=None cookies must also be Secure")
    if name.startswith("__Secure-") and not secure:
        raise ValueError("__Secure- cookies must have the Secure attribute")
    if name.startswith("__Host-") and (not secure or path != "/" or domain is not None):
        raise ValueError("__Host- cookies require Secure, Path=/, and no Domain attribute")
    max_age = options.get("max_age")
    if delete:
        max_age = 0
    elif max_age is not None:
        if isinstance(max_age, bool) or not isinstance(max_age, int) or not -(2 ** 31) <= max_age <= 2 ** 31 - 1:
            raise ValueError("cookie max_age must be a 32-bit integer")
    expires = options.get("expires")
    if delete:
        expires = "Thu, 01 Jan 1970 00:00:00 GMT"
    elif expires is not None:
        if not isinstance(expires, str) or len(expires) > 128 or any(ord(char) < 0x20 or ord(char) > 0x7e for char in expires):
            raise ValueError("cookie expires must be a valid HTTP date")
        try:
            parsed = email.utils.parsedate_to_datetime(expires)
            if parsed is None or parsed.tzinfo is None:
                raise ValueError
            expires = email.utils.format_datetime(parsed.astimezone(datetime.timezone.utc), usegmt=True)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("cookie expires must be a valid HTTP date") from None
    parts = [name + "=" + value, "Path=" + path]
    if domain is not None:
        parts.append("Domain=" + domain)
    if max_age is not None:
        parts.append("Max-Age=" + str(max_age))
    if expires is not None:
        parts.append("Expires=" + expires)
    if secure:
        parts.append("Secure")
    if http_only:
        parts.append("HttpOnly")
    if same_site is not None:
        parts.append("SameSite=" + same_site)
    header = "; ".join(parts)
    if len(header) > 4096:
        raise ValueError("Set-Cookie header is too large")
    return header


def _delete_cookie(name, options=None):
    return _cookie_header(name, "", options, delete=True)

def _validate_percent_encoding(value):
    if not isinstance(value, str) or re.search(r"%(?![0-9A-Fa-f]{2})", value):
        raise ValueError("malformed percent-encoding")


def _parse_cookie_header(value):
    if not isinstance(value, str):
        raise ValueError("cookie header must be text")
    if len(value) > MAX_COOKIE_HEADER:
        raise ValueError("cookie header is too large")
    result = {}
    if not value:
        return result
    for pair in value.split(";"):
        pair = pair.strip()
        if not pair:
            continue
        if "=" not in pair:
            raise ValueError("malformed cookie pair")
        name, item = pair.split("=", 1)
        name, item = name.strip(), item.strip()
        if not COOKIE_NAME.fullmatch(name):
            raise ValueError("invalid cookie name")
        if len(item) > 4096 or any(ord(char) < 0x21 or ord(char) > 0x7e or char == ";" for char in item):
            raise ValueError("invalid cookie value")
        if item.startswith('"') and item.endswith('"') and len(item) >= 2:
            item = item[1:-1]
        elif '"' in item:
            raise ValueError("malformed quoted cookie value")
        result[name] = item
        if len(result) > MAX_COOKIE_COUNT:
            raise ValueError("too many request cookies")
    return result
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
TAG = re.compile(r"^[A-Za-z][A-Za-z0-9:-]*$")
@dataclass
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
@dataclass
class Page:
    title: str
    body: Any
    options: dict = field(default_factory=dict)
def _validate_response_header_value(value):
    if not isinstance(value, str):
        raise ValueError("response header values must be strings")
    if len(value) > 8192 or any((ord(char) < 32 and char != "\t") or ord(char) == 127 or ord(char) > 255 for char in value):
        raise ValueError("response header value contains invalid control characters")


@dataclass
class Response:
    body: Any = ""
    status: int = 200
    headers: dict = field(default_factory=dict)
    content_type: str = "text/html; charset=utf-8"

    def __post_init__(self):
        if isinstance(self.status, bool) or not isinstance(self.status, int) or not 200 <= self.status <= 599:
            raise ValueError("response status must be an integer from 200 to 599")
        if not isinstance(self.body, (str, bytes)):
            raise ValueError("response body must be text or bytes")
        if self.status in {204, 205, 304} and self.body not in ("", b""):
            raise ValueError("responses with status 204, 205, or 304 cannot contain a body")
        if not isinstance(self.content_type, str) or not self.content_type.strip():
            raise ValueError("response content type must be a non-empty string")
        if len(self.content_type) > 512 or any(ord(char) < 32 or ord(char) == 127 or ord(char) > 255 for char in self.content_type):
            raise ValueError("response content type contains invalid control characters")
        if not isinstance(self.headers, dict):
            raise ValueError("response headers must be an object")
        if len(self.headers) > 100:
            raise ValueError("response cannot contain more than 100 headers")
        managed = {
            "content-type", "content-length", "transfer-encoding", "connection",
            "date", "server", "keep-alive", "proxy-connection", "proxy-authenticate", "proxy-authorization",
            "te", "trailer", "upgrade", "x-content-type-options", "x-frame-options",
            "referrer-policy", "content-security-policy", "permissions-policy",
        }
        for name, value in self.headers.items():
            if not isinstance(name, str) or len(name) > 256 or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]+", name):
                raise ValueError("response header name is invalid")
            lowered = name.lower()
            if lowered in managed:
                raise ValueError("response header is managed by the LUMA Web server: " + name)
            if lowered == "set-cookie" and isinstance(value, (list, tuple)):
                if not value:
                    raise ValueError("Set-Cookie must contain at least one header value")
                if len(value) > MAX_SET_COOKIE_HEADERS:
                    raise ValueError("response cannot contain more than 20 Set-Cookie headers")
                total_size = 0
                for cookie_value in value:
                    _validate_response_header_value(cookie_value)
                    total_size += len(cookie_value)
                if total_size > MAX_SET_COOKIE_BYTES:
                    raise ValueError("combined Set-Cookie headers are too large")
            else:
                _validate_response_header_value(value)


def _response_header_items(headers):
    for name, value in headers.items():
        if name.lower() == "set-cookie" and isinstance(value, (list, tuple)):
            for cookie_value in value:
                yield name, cookie_value
        else:
            yield name, value


@dataclass
class Route:
    path: str
    method: str
    handler: Any
    pattern: Any
    api: bool = False

def _local_asset(value, label):
    if not isinstance(value, str) or not value.startswith("/") or value.startswith("//") or "\\" in value:
        raise ValueError(f"{label} must be a local absolute path beginning with /")
    if any(ord(ch) < 32 for ch in value) or value.lower().startswith(("/javascript:", "/data:")):
        raise ValueError(f"invalid {label}")
    return value

def _page_options(options):
    if options is None: return {}
    if not isinstance(options, dict): raise ValueError("page options must be an object")
    allowed = {"description", "lang", "theme_color", "body_class", "favicon", "stylesheets", "scripts", "theme"}
    unknown = set(options) - allowed
    if unknown: raise ValueError("unknown page option(s): " + ", ".join(sorted(map(str, unknown))))
    result = dict(options)
    lang = result.get("lang", "en")
    if not isinstance(lang, str) or not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang):
        raise ValueError("page lang must be a valid language tag")
    result["lang"] = lang
    if "theme" in result and (not isinstance(result["theme"], str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", result["theme"])): raise ValueError("theme must be a valid theme name")
    for key in ("description", "theme_color", "body_class"):
        if key in result and not isinstance(result[key], str): raise ValueError(f"{key} must be a string")
    if "favicon" in result: result["favicon"] = _local_asset(result["favicon"], "favicon")
    for key in ("stylesheets", "scripts"):
        values = result.get(key, [])
        if not isinstance(values, list): raise ValueError(f"{key} must be a list of local paths")
        result[key] = [_local_asset(value, key[:-1]) for value in values]
    return result

def element(tag, attrs=None, children=None):
    if not isinstance(tag, str) or not TAG.fullmatch(tag): raise ValueError("invalid HTML tag")
    attrs = attrs or {}
    if not isinstance(attrs, dict): raise ValueError("attributes must be an object")
    for key in attrs:
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z_:][A-Za-z0-9_.:-]*", key) or key.lower().startswith("on"):
            raise ValueError("invalid or unsafe HTML attribute")
    kids = [] if children is None else children if isinstance(children, list) else [children]
    return Element(tag, dict(attrs), kids)

def _inline_style(values):
    if not isinstance(values, dict): raise ValueError("style attribute must be an object")
    declarations=[]
    for key, value in values.items():
        prop=re.sub(r"(?<!^)([A-Z])",r"-\1",str(key)).lower()
        if not re.fullmatch(r"--[A-Za-z0-9_-]+|[a-z][a-z0-9-]*",prop):
            raise ValueError("invalid inline CSS property")
        if isinstance(value, bool) or value is None: raise ValueError("inline CSS values must be strings or numbers")
        text=str(value).strip()
        lowered=text.lower()
        if any(token in lowered for token in ("</style", "javascript:", "expression(", "{", "}", "<", ">", ";")):
            raise ValueError("unsafe inline CSS value")
        declarations.append(f"{prop}: {text}")
    return "; ".join(declarations)

def render(value):
    if value is None or value is False: return ""
    if isinstance(value, Element):
        attrs=[]
        for key,val in value.attrs.items():
            if val is None or val is False: continue
            key = "class" if key == "className" else key
            if val is True: attrs.append(key)
            else:
                if key == "style" and isinstance(val, dict): val = _inline_style(val)
                attrs.append(f'{key}="{html.escape(str(val), quote=True)}"')
        opening="<"+value.tag+(" "+" ".join(attrs) if attrs else "")+">"
        if value.tag.lower() in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}: return opening
        return opening+"".join(render(x) for x in value.children)+f"</{value.tag}>"
    if isinstance(value,(list,tuple)): return "".join(render(x) for x in value)
    return html.escape(str(value), quote=False)

def make_route(path):
    if not isinstance(path,str) or not path.startswith("/") or "\x00" in path: raise ValueError("routes must be absolute paths")
    names=[]; pieces=[]
    for part in path.strip("/").split("/") if path!="/" else []:
        if part.startswith("{") and part.endswith("}"):
            name=part[1:-1]
            if not IDENT.fullmatch(name): raise ValueError("invalid route parameter")
            names.append(name); pieces.append(f"(?P<{name}>[^/]+)")
        else: pieces.append(re.escape(part))
    return re.compile("^/"+"/".join(pieces)+"/?$"),names


def _theme_css(name, tokens):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", name):
        raise ValueError("theme name must start with a letter and contain only letters, numbers, _ or -")
    if not isinstance(tokens, dict) or not tokens:
        raise ValueError("theme expects a non-empty object of token groups")
    allowed_groups = {"colors": "color", "spacing": "space", "radii": "radius", "fonts": "font", "shadows": "shadow", "sizes": "size"}
    declarations = []
    for group, values in tokens.items():
        if group not in allowed_groups or not isinstance(values, dict) or not values:
            raise ValueError("theme groups must be colors, spacing, radii, fonts, shadows, or sizes with non-empty objects")
        prefix = allowed_groups[group]
        for key, value in values.items():
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key):
                raise ValueError("invalid design token name")
            if isinstance(value, bool) or value is None or not isinstance(value, (str, int, float)):
                raise ValueError("design token values must be strings or numbers")
            text = str(value).strip()
            lowered = text.lower()
            if not text or any(char in text for char in ";{}<>\\\\") or any(term in lowered for term in ("javascript:", "expression(", "url(", "</style")):
                raise ValueError("unsafe design token value")
            declarations.append(f"--luma-{prefix}-{key.replace('_', '-')}: {text};")
    if not declarations:
        raise ValueError("theme has no design tokens")
    return f':root[data-luma-theme="{name}"] {{\n  ' + "\n  ".join(declarations) + "\n}"

def css_object(selector, values):
    if not re.fullmatch(r"[A-Za-z0-9_#.*\-\[\]=\"' :>+~(),]+",selector): raise ValueError("invalid CSS selector")
    parts=[]
    for key,value in values.items():
        prop=re.sub(r"(?<!^)([A-Z])",r"-\1",str(key)).lower()
        if not re.fullmatch(r"--[A-Za-z0-9_-]+|[a-z][a-z0-9-]*",prop): raise ValueError("invalid CSS property")
        text=str(value).strip()
        if any(x in text.lower() for x in ("</style","javascript:","expression(")): raise ValueError("unsafe CSS value")
        parts.append(f"{prop}: {text};")
    return selector+" {\n  "+"\n  ".join(parts)+"\n}"

class Database:
    def __init__(self,path,root):
        self.path=(root/str(path)).resolve()
        try: self.path.relative_to(root.resolve())
        except ValueError: raise ValueError("database path must stay inside the project")
        self.path.parent.mkdir(parents=True,exist_ok=True)
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10); db.row_factory=sqlite3.Row; return db
    def luma_property(self,name):
        if name=="table": return NativeFunction("database.table",self.table,1,1)
        if name=="execute": return NativeFunction("database.execute",self.execute,1,2)
        raise AttributeError(name)
    def table(self,name):
        if not isinstance(name,str) or not IDENT.fullmatch(name): raise ValueError("invalid table name")
        return Table(self,name)
    def execute(self,sql,params=None):
        if not isinstance(sql,str) or not sql.strip(): raise ValueError("SQL must be non-empty")
        with self.connect() as db:
            cur=db.execute(sql,tuple(params or []))
            return {"rows":[dict(x) for x in cur.fetchall()] if cur.description else [],"rowcount":cur.rowcount,"lastrowid":cur.lastrowid}

class Table:
    def __init__(self,db,name): self.db,self.name=db,name
    def luma_property(self,name):
        methods={"create":(self.create,1,1),"insert":(self.insert,1,1),"all":(self.all,0,0),"find":(self.find,2,2),"delete":(self.delete,1,1),"count":(self.count,0,0)}
        if name not in methods: raise AttributeError(name)
        fn,lo,hi=methods[name]; return NativeFunction("table."+name,fn,lo,hi)
    def create(self,columns):
        if not isinstance(columns,dict) or not columns: raise ValueError("create expects column definitions")
        parts=[]
        for name,kind in columns.items():
            if not IDENT.fullmatch(str(name)): raise ValueError("invalid column name")
            kind=str(kind).upper()
            if kind not in {"TEXT","INTEGER","REAL","BLOB"}: raise ValueError("unsupported SQLite type")
            parts.append(f'"{name}" {kind}')
        with self.db.connect() as con: con.execute(f'CREATE TABLE IF NOT EXISTS "{self.name}" ({", ".join(parts)})')
        return self
    def insert(self,values):
        if not isinstance(values,dict) or not values: raise ValueError("insert expects a non-empty object")
        keys=list(values)
        if any(not IDENT.fullmatch(str(k)) for k in keys): raise ValueError("invalid column name")
        cols=", ".join(f'"{k}"' for k in keys); marks=", ".join("?" for _ in keys)
        with self.db.connect() as con: return con.execute(f'INSERT INTO "{self.name}" ({cols}) VALUES ({marks})',tuple(values[k] for k in keys)).lastrowid
    def all(self):
        with self.db.connect() as con: return [dict(x) for x in con.execute(f'SELECT * FROM "{self.name}" ORDER BY rowid DESC').fetchall()]
    def find(self,column,value):
        if not IDENT.fullmatch(str(column)): raise ValueError("invalid column name")
        with self.db.connect() as con:
            row=con.execute(f'SELECT * FROM "{self.name}" WHERE "{column}" = ? LIMIT 1',(value,)).fetchone()
            return dict(row) if row else None
    def delete(self,rowid):
        with self.db.connect() as con: return con.execute(f'DELETE FROM "{self.name}" WHERE rowid = ?',(rowid,)).rowcount
    def count(self):
        with self.db.connect() as con: return con.execute(f'SELECT COUNT(*) FROM "{self.name}"').fetchone()[0]

def _etag_matches(value, etag):
    if not isinstance(value, str):
        return False
    for candidate in value.split(","):
        candidate = candidate.strip()
        if candidate == "*" or candidate == etag or (candidate.startswith("W/") and candidate[2:] == etag):
            return True
    return False


def _is_not_modified(headers, etag, modified_time):
    if "if-none-match" in headers:
        return _etag_matches(headers.get("if-none-match"), etag)
    value = headers.get("if-modified-since")
    if not isinstance(value, str) or len(value) > 128:
        return False
    try:
        parsed = email.utils.parsedate_to_datetime(value)
        if parsed is None or parsed.tzinfo is None:
            return False
        return int(modified_time) <= int(parsed.timestamp())
    except (TypeError, ValueError, OverflowError):
        return False


def _allowed_methods(routes, path):
    methods = set()
    for route in routes:
        if route.pattern.fullmatch(path):
            methods.add(route.method)
    if not methods:
        return []
    if "GET" in methods:
        methods.add("HEAD")
    methods.add("OPTIONS")
    order = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
    return [method for method in order if method in methods]


class LumaWebApp:
    def __init__(self,root,entry="src/main.luma",dev=False):
        self.root=Path(root).resolve(); self.entry=entry; self.dev=dev
        self.routes=[]; self.middleware=[]; self.styles=[]; self.themes={}; self.components={}; self._csrf=threading.local(); self._component_state=threading.local(); self._lock=threading.RLock(); self.stamp=0
        self.reload()
    def reload(self):
        from .cli import compile_source
        from .interpreter import Interpreter
        path=(self.root/self.entry).resolve()
        try: path.relative_to(self.root)
        except ValueError: raise ValueError("entry point must be inside project root")
        source=path.read_text(encoding="utf-8"); interp=Interpreter(source=source,filename=str(path))
        self.routes=[]; self.middleware=[]; self.styles=[]; self.themes={}; self.components={}
        def add_route(path,handler,method="GET",is_api=False):
            pattern,names=make_route(path); method=str(method).upper()
            if method not in {"GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"}: raise ValueError("unsupported HTTP method")
            if any(r.path==path and r.method==method for r in self.routes): raise ValueError("duplicate route")
            self.routes.append(Route(path,method,handler,pattern,is_api))
        def page(title,body,options=None): return Page(str(title),body,_page_options(options))
        def api(path,method,handler): return add_route(path,handler,method,True)
        def style(selector,values): self.styles.append(css_object(str(selector),values))
        def register_theme(name,tokens):
            name=str(name)
            if name in self.themes: raise ValueError("duplicate LUMA theme: "+name)
            self.themes[name]=_theme_css(name,tokens)
        def register_component(name,handler):
            if not isinstance(name,str) or not re.fullmatch(r"[A-Z][A-Za-z0-9_]{0,63}",name):
                raise ValueError("component names must start with an uppercase letter")
            if not isinstance(handler,LumaFunction):
                raise ValueError("component handler must be a LUMA function")
            if name in self.components: raise ValueError("duplicate LUMA component: "+name)
            self.components[name]=handler
            return name
        def use_component(name,props=None,children=None):
            if not isinstance(name,str) or name not in self.components:
                raise ValueError("unknown LUMA component: "+str(name))
            if props is None: props={}
            if not isinstance(props,dict): raise ValueError("component props must be an object")
            kids=[] if children is None else children if isinstance(children,list) else [children]
            depth=getattr(self._component_state,"depth",0)
            if depth>=32: raise ValueError("LUMA component nesting limit exceeded")
            self._component_state.depth=depth+1
            try:
                result=self.interpreter.invoke_luma(self.components[name],[dict(props),kids])
            finally:
                self._component_state.depth=depth
            if not isinstance(result,(Element,list,tuple,str,int,float,bool,type(None))):
                raise ValueError("LUMA components must return an element, children, or text")
            return result
        def css(text):
            if not isinstance(text,str) or "</style" in text.lower(): raise ValueError("unsafe CSS")
            self.styles.append(text)
        def redirect(path,status=303):
            if not str(path).startswith("/") or str(path).startswith("//"): raise ValueError("redirect must be local")
            return Response("",status,{"Location":str(path)})
        def json_response(data,status=200):
            return Response(json.dumps(data,ensure_ascii=False),status,{},"application/json; charset=utf-8")
        def make_response(body="",status=200,headers=None,content_type="text/html; charset=utf-8"):
            return Response(body,status,dict(headers or {}),content_type)
        def csrf():
            return element("input",{"type":"hidden","name":"csrf_token","value":getattr(self._csrf,"token","")})
        builtins={
            "route":NativeFunction("route",lambda path,*args:add_route(path,args[-1],args[0] if len(args)==2 else "GET"),2,3),
            "api":NativeFunction("api",api,3,3),"page":NativeFunction("page",page,2,3),
            "element":NativeFunction("element",element,1,3),"style":NativeFunction("style",style,2,2),
            "theme":NativeFunction("theme",register_theme,2,2),
            "component":NativeFunction("component",register_component,2,2),"use_component":NativeFunction("use_component",use_component,1,3),
            "css":NativeFunction("css",css,1,1),"redirect":NativeFunction("redirect",redirect,1,2),
            "json":NativeFunction("json",json_response,1,2),"respond":NativeFunction("respond",make_response,0,4),
            "middleware":NativeFunction("middleware",lambda fn:self.middleware.append(fn),1,1),
            "sqlite":NativeFunction("sqlite",lambda path:Database(path,self.root),1,1),
            "csrf":NativeFunction("csrf",csrf,0,0),
            "cookie":NativeFunction("cookie",_cookie_header,2,3),
            "delete_cookie":NativeFunction("delete_cookie",_delete_cookie,1,2)}
        for name,value in builtins.items(): interp.globals.define(name,value,True)
        interp.run(compile_source(source,str(path)))
        self.interpreter=interp; self.stamp=self.source_stamp()
    def source_stamp(self):
        files=[]
        for folder in (self.root/"src",self.root/"public"):
            if folder.exists():
                files.extend(p for p in folder.rglob("*") if p.is_file())
        return max((p.stat().st_mtime_ns for p in files),default=0)

    def fresh(self):
        if self.dev:
            stamp=self.source_stamp()
            if stamp!=self.stamp:
                with self._lock:
                    if stamp!=self.stamp:
                        previous=(self.routes,self.middleware,self.styles,self.themes,self.components,self.interpreter)
                        try:
                            self.reload()
                        except Exception as exc:
                            self.routes,self.middleware,self.styles,self.themes,self.components,self.interpreter=previous
                            self.stamp=stamp
                            print("LUMA Web reload failed: "+str(exc))
    def static(self,path,headers=None):
        base=(self.root/"public").resolve(); target=(base/path.lstrip("/")).resolve()
        try: target.relative_to(base)
        except ValueError: return Response("Not found",404)
        if not target.is_file(): return None
        stat=target.stat()
        data=target.read_bytes()
        kind=mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        etag='"'+hashlib.sha256(data).hexdigest()+'"'
        last_modified=email.utils.formatdate(stat.st_mtime,usegmt=True)
        response_headers={"Cache-Control":"public, max-age=3600","ETag":etag,"Last-Modified":last_modified}
        content_type=kind+"; charset=utf-8" if kind.startswith("text/") or kind in {"application/javascript","application/json"} else kind
        if _is_not_modified(headers or {},etag,stat.st_mtime):
            return Response("",304,response_headers,content_type)
        if content_type != kind:
            return Response(data.decode("utf-8",errors="replace"),200,response_headers,content_type)
        return Response(data,200,response_headers,kind)
    def dispatch(self,method,target,headers,body):
        method=str(method).upper()
        self.fresh()
        if not isinstance(target, str) or len(target) > MAX_REQUEST_TARGET:
            return Response("Request target too long",414)
        if any(ord(char) < 0x20 or ord(char) == 0x7f for char in target):
            return Response("Invalid request target",400)
        try:
            parsed=urllib.parse.urlsplit(target)
            raw_path=parsed.path
            if parsed.scheme or parsed.netloc or parsed.fragment or "#" in target:
                raise ValueError("invalid request target form")
            if not raw_path.startswith("/") or raw_path.startswith("//"):
                raise ValueError("request path must be origin-form")
            if len(raw_path) > MAX_REQUEST_PATH or len(parsed.query) > MAX_REQUEST_TARGET:
                return Response("Request target too long",414)
            _validate_percent_encoding(raw_path)
            _validate_percent_encoding(parsed.query)
            if re.search(r"%(?:2f|5c)", raw_path, re.IGNORECASE):
                raise ValueError("encoded path separators are not allowed")
            path=urllib.parse.unquote(raw_path, encoding="utf-8", errors="strict")
            if len(path) > MAX_REQUEST_PATH or "\\" in path:
                raise ValueError("invalid decoded request path")
            if any(ord(char) < 0x20 or ord(char) == 0x7f for char in path):
                raise ValueError("control characters are not allowed in paths")
            if any(segment in {".", ".."} for segment in path.split("/")):
                raise ValueError("dot segments are not allowed in paths")
        except (UnicodeDecodeError,ValueError):
            return Response("Invalid request target",400)
        headers_normalized={str(k).lower():str(v) for k,v in headers.items()}
        internal=None
        if path=="/__luma/client.js": internal=Response(CLIENT_JS,200,{},"application/javascript; charset=utf-8")
        elif path=="/__luma/reload": internal=Response(str(self.stamp),200,{"Cache-Control":"no-store"},"text/plain; charset=utf-8")
        elif path.startswith("/__luma/"): return Response("Not found",404)
        if internal is not None:
            if method=="OPTIONS": return Response("",204,{"Allow":"GET, HEAD, OPTIONS"})
            if method not in {"GET","HEAD"}: return Response("Method Not Allowed",405,{"Allow":"GET, HEAD, OPTIONS"})
            return internal
        static=self.static(path,headers_normalized)
        if static is not None:
            if method=="OPTIONS": return Response("",204,{"Allow":"GET, HEAD, OPTIONS"})
            if method not in {"GET","HEAD"}: return Response("Method Not Allowed",405,{"Allow":"GET, HEAD, OPTIONS"})
            return static
        if len(body)>MAX_BODY: return Response("Request body too large",413)
        raw_content_type=headers_normalized.get("content-type","")
        content_type=raw_content_type.split(";",1)[0].strip().lower()
        try:
            query_all=urllib.parse.parse_qs(
                parsed.query, keep_blank_values=True, max_num_fields=MAX_REQUEST_FIELDS,
                encoding="utf-8", errors="strict"
            )
            form_all={}
            payload=None
            if body and content_type=="application/json":
                payload=json.loads(body.decode("utf-8"))
                if not isinstance(payload,(dict,list)): return Response("JSON body must be an object or array",400)
            elif body and content_type=="application/x-www-form-urlencoded":
                form_text=body.decode("utf-8")
                _validate_percent_encoding(form_text)
                form_all=urllib.parse.parse_qs(
                    form_text, keep_blank_values=True, max_num_fields=MAX_REQUEST_FIELDS,
                    encoding="utf-8", errors="strict"
                )
            elif body: return Response("Unsupported request content type",415)
            cookies=_parse_cookie_header(headers_normalized.get("cookie",""))
        except (UnicodeDecodeError,json.JSONDecodeError,ValueError):
            return Response("Invalid request data",400)
        query={k:v[-1] for k,v in query_all.items()}
        form={k:v[-1] for k,v in form_all.items()}
        token=cookies.get("luma_csrf")
        if method in {"GET","HEAD"} and not token: token=secrets.token_urlsafe(24)
        self._csrf.token=token or ""
        matched=None; params={}
        for route in self.routes:
            if route.method==method:
                m=route.pattern.fullmatch(path)
                if m: matched=route; params={k:v for k,v in m.groupdict().items()}; break
        if matched is None and method=="HEAD":
            for route in self.routes:
                if route.method=="GET":
                    m=route.pattern.fullmatch(path)
                    if m: matched=route; params={k:v for k,v in m.groupdict().items()}; break
        if matched is None:
            allowed=_allowed_methods(self.routes,path)
            if method=="OPTIONS" and allowed:
                return Response("",204,{"Allow":", ".join(allowed)})
            if allowed:
                return Response("Method Not Allowed",405,{"Allow":", ".join(allowed)})
            return Response("Not found",404)
        if method in {"POST","PUT","PATCH","DELETE"}:
            supplied=headers_normalized.get("x-csrf-token") or form.get("csrf_token")
            if not token or not supplied or not secrets.compare_digest(token,supplied): return Response("CSRF validation failed",403)
        request={
            "method":method, "path":path, "route":matched.path, "route_method":matched.method, "is_api":matched.api,
            "params":params, "query":query, "query_all":query_all,
            "headers":headers, "headers_normalized":headers_normalized,
            "cookies":cookies, "form":form, "form_all":form_all, "json":payload,
            "content_type":content_type, "body_size":len(body),
        }
        try:
            for fn in self.middleware:
                result=self.interpreter.invoke_luma(fn,[request])
                if isinstance(result,Response): return result
            result=self.interpreter.invoke_luma(matched.handler,[request])
            if isinstance(result,Page):
                options=result.options
                head=["<meta charset=\"utf-8\">","<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
                      f"<title>{html.escape(result.title)}</title>"]
                if "description" in options: head.append(f'<meta name="description" content="{html.escape(options["description"],quote=True)}">')
                if "theme_color" in options: head.append(f'<meta name="theme-color" content="{html.escape(options["theme_color"],quote=True)}">')
                if "favicon" in options: head.append(f'<link rel="icon" href="{html.escape(options["favicon"],quote=True)}">')
                for href in options.get("stylesheets", []): head.append(f'<link rel="stylesheet" href="{html.escape(href,quote=True)}">')
                head.append("<style>"+"".join(self.styles)+"".join(self.themes.values())+"</style>")
                body_class=options.get("body_class","")
                body_attr=f' class="{html.escape(body_class,quote=True)}"' if body_class else ""
                custom_scripts="".join(f'<script src="{html.escape(path,quote=True)}" defer></script>' for path in options.get("scripts", []))
                theme_attr=(' data-luma-theme="'+html.escape(options["theme"],quote=True)+'"') if options.get("theme") else ""
                body_html=("<!doctype html><html lang=\""+html.escape(options.get("lang","en"),quote=True)+"\""+theme_attr+"><head>"
                    +"".join(head)+"</head><body"+body_attr+">"+render(result.body)
                    +'<script src="/__luma/client.js" defer></script><script src="/luma.js" defer></script>'
                    +custom_scripts+"</body></html>")
                result=Response(body_html)
            elif not isinstance(result,Response):
                result=Response(json.dumps(result,ensure_ascii=False) if matched.api else render(result),200,{},"application/json; charset=utf-8" if matched.api else "text/html; charset=utf-8")
            if token and method in {"GET","HEAD"}:
                secure="; Secure" if os.environ.get("LUMA_SECURE_COOKIES")=="1" else ""
                csrf_header=f"luma_csrf={token}; Path=/; SameSite=Strict; HttpOnly{secure}"
                cookie_key=next((key for key in result.headers if key.lower()=="set-cookie"),None)
                if cookie_key is None:
                    result.headers["Set-Cookie"]=csrf_header
                else:
                    existing=result.headers[cookie_key]
                    values=[existing] if isinstance(existing,str) else list(existing)
                    if len(values) >= MAX_SET_COOKIE_HEADERS or sum(len(value) for value in values) + len(csrf_header) > MAX_SET_COOKIE_BYTES:
                        raise ValueError("application cookies leave no room for the automatic CSRF cookie")
                    result.headers[cookie_key]=values+[csrf_header]
            return result
        except Exception as exc:
            return Response("Internal Server Error" if not self.dev else "Internal Server Error: "+str(exc),500)

CLIENT_JS = r"""(()=> {
"use strict";
const luma = {
  fetch: (url, options = {}) => fetch(url, { credentials: "same-origin", ...options }),
  json: async (url, options = {}) => {
    const headers = new Headers(options.headers || {});
    if (!headers.has("Accept")) headers.set("Accept", "application/json");
    const response = await luma.fetch(url, { ...options, headers });
    const text = await response.text();
    let data = null;
    if (text) {
      try { data = JSON.parse(text); }
      catch (_) { throw new Error("The server returned an invalid JSON response (HTTP " + response.status + ")."); }
    }
    if (!response.ok) {
      const message = data && (data.error || data.message);
      throw new Error(message || ("Request failed (HTTP " + response.status + ")."));
    }
    return data;
  },
  on: (selector, eventName, handler, options = {}) => {
    if (typeof selector !== "string" || typeof eventName !== "string" || typeof handler !== "function") {
      throw new TypeError("luma.on expects a selector, event name, and handler.");
    }
    const root = options.root || document;
    const listener = event => {
      const origin = event.target instanceof Element ? event.target : event.target && event.target.parentElement;
      const target = origin && origin.closest(selector);
      if (target && (root === document || root === target || root.contains(target))) handler(event, target);
    };
    root.addEventListener(eventName, listener, options.listenerOptions || false);
    let active = true;
    return () => {
      if (!active) return;
      active = false;
      root.removeEventListener(eventName, listener, options.listenerOptions || false);
    };
  },
  state: (initial, render) => {
    let value = initial;
    let active = true;
    const subscribers = new Set();
    const notify = () => {
      if (!active) return;
      if (typeof render === "function") render(value);
      for (const subscriber of Array.from(subscribers)) subscriber(value);
    };
    const set = next => {
      if (!active) return value;
      value = typeof next === "function" ? next(value) : next;
      notify();
      return value;
    };
    return {
      get: () => value,
      set,
      update: updater => {
        if (typeof updater !== "function") throw new TypeError("state.update expects a function.");
        return set(updater);
      },
      subscribe: (subscriber, options = {}) => {
        if (!active || typeof subscriber !== "function") throw new TypeError("state.subscribe expects a function.");
        subscribers.add(subscriber);
        if (options.immediate) subscriber(value);
        let subscribed = true;
        return () => { if (subscribed) { subscribed = false; subscribers.delete(subscriber); } };
      },
      destroy: () => { active = false; subscribers.clear(); }
    };
  },
  bindText: (selector, signal, root = document) => {
    if (!signal || typeof signal.get !== "function" || typeof signal.subscribe !== "function") {
      throw new TypeError("luma.bindText expects a LUMA state object.");
    }
    const nodes = typeof selector === "string" ? Array.from(root.querySelectorAll(selector)) : [selector];
    const update = value => nodes.forEach(node => { if (node) node.textContent = value == null ? "" : String(value); });
    update(signal.get());
    return signal.subscribe(update);
  },
  bindValue: (selector, signal, root = document) => {
    if (!signal || typeof signal.get !== "function" || typeof signal.set !== "function" || typeof signal.subscribe !== "function") {
      throw new TypeError("luma.bindValue expects a writable LUMA state object.");
    }
    const nodes = typeof selector === "string" ? Array.from(root.querySelectorAll(selector)) : [selector];
    const update = value => nodes.forEach(node => {
      if (node && node.value !== String(value == null ? "" : value)) node.value = value == null ? "" : String(value);
    });
    const listeners = nodes.filter(Boolean).map(node => {
      const listener = () => signal.set(node.value);
      node.addEventListener("input", listener);
      return () => node.removeEventListener("input", listener);
    });
    update(signal.get());
    const unsubscribe = signal.subscribe(update);
    return () => { unsubscribe(); listeners.forEach(remove => remove()); };
  },
  render: (target, dependencies, renderFn, options = {}) => {
    if (typeof renderFn !== "function") throw new TypeError("luma.render expects a render function.");
    if (!options || typeof options !== "object" || Array.isArray(options)) throw new TypeError("luma.render options must be an object.");
    const signals = Array.isArray(dependencies) ? dependencies : [dependencies];
    if (!signals.length || signals.some(signal => !signal || typeof signal.get !== "function" || typeof signal.subscribe !== "function")) {
      throw new TypeError("luma.render expects one or more LUMA state objects.");
    }
    const subscriptions = Array.from(new Set(signals));
    const root = options.root || document;
    const targets = typeof target === "string"
      ? Array.from(root.querySelectorAll(target))
      : target && typeof target.replaceChildren === "function" ? [target] : [];
    if (!targets.length) throw new TypeError("luma.render could not find a target element.");
    let active = true;
    const reportError = error => {
      if (typeof options.onError === "function") options.onError(error);
      else if (typeof console !== "undefined" && typeof console.error === "function") console.error("LUMA reactive render failed:", error);
    };
    const draw = initial => {
      if (!active) return;
      try {
        const values = signals.map(signal => signal.get());
        const fragments = targets.map(element => {
          const doc = element.ownerDocument || document;
          const fragment = doc.createDocumentFragment();
          const append = (parent, value) => {
            if (value == null || typeof value === "boolean") return;
            if (Array.isArray(value)) { value.forEach(child => append(parent, child)); return; }
            if (typeof value === "string" || typeof value === "number" || typeof value === "bigint") {
              parent.appendChild(doc.createTextNode(String(value)));
              return;
            }
            if (value && typeof value.nodeType === "number" && typeof value.cloneNode === "function") {
              parent.appendChild(value);
              return;
            }
            throw new TypeError("luma.render output must contain DOM nodes, text, numbers, arrays, or null.");
          };
          append(fragment, renderFn(...values, element));
          return fragment;
        });
        targets.forEach((element, index) => element.replaceChildren(fragments[index]));
      } catch (error) {
        if (initial) throw error;
        reportError(error);
      }
    };
    draw(true);
    const unsubscribers = [];
    try {
      subscriptions.forEach(signal => unsubscribers.push(signal.subscribe(() => draw(false))));
    } catch (error) {
      unsubscribers.forEach(unsubscribe => unsubscribe());
      throw error;
    }
    return {
      refresh: () => { if (active) draw(false); return targets.length; },
      destroy: () => {
        if (!active) return;
        active = false;
        unsubscribers.forEach(unsubscribe => unsubscribe());
      },
      get active() { return active; },
      get targetCount() { return targets.length; }
    };
  },
  ready: callback => {
    if (typeof callback !== "function") throw new TypeError("luma.ready expects a function.");
    if (document.readyState === "loading") {
      const listener = () => { document.removeEventListener("DOMContentLoaded", listener); callback(); };
      document.addEventListener("DOMContentLoaded", listener);
    } else callback();
  },
  mount: (selector, setup, options = {}) => {
    if (typeof selector !== "string" || !selector.trim() || typeof setup !== "function") {
      throw new TypeError("luma.mount expects a CSS selector and a setup function.");
    }
    const root = options.root || document;
    const observe = options.observe !== false && typeof MutationObserver === "function";
    const mounted = new Map();
    let active = true;
    const isElement = node => !!node && node.nodeType === 1 && typeof node.matches === "function";
    const collect = scope => {
      const found = [];
      if (isElement(scope) && scope.matches(selector)) found.push(scope);
      if (scope && typeof scope.querySelectorAll === "function") {
        for (const node of scope.querySelectorAll(selector)) found.push(node);
      }
      return found;
    };
    const reportError = (error, node, phase) => {
      if (typeof options.onError === "function") options.onError(error, node, phase);
      else if (typeof console !== "undefined" && typeof console.error === "function") console.error("LUMA component " + phase + " failed:", error);
    };
    const mountNode = (node, fromObserver = false) => {
      if (!active || mounted.has(node)) return;
      try {
        const cleanup = setup(node);
        if (cleanup != null && typeof cleanup !== "function") {
          throw new TypeError("A mounted component setup function must return a cleanup function or nothing.");
        }
        mounted.set(node, cleanup || null);
      } catch (error) {
        if (!fromObserver) throw error;
        reportError(error, node, "mount");
      }
    };
    const mountTree = (scope, fromObserver = false) => collect(scope).forEach(node => mountNode(node, fromObserver));
    const unmountNode = node => {
      if (!mounted.has(node)) return;
      const cleanup = mounted.get(node);
      mounted.delete(node);
      if (cleanup) {
        try { cleanup(); }
        catch (error) { reportError(error, node, "cleanup"); }
      }
    };
    const unmountTree = scope => {
      const nodes = [];
      if (isElement(scope) && mounted.has(scope)) nodes.push(scope);
      if (scope && typeof scope.querySelectorAll === "function") {
        for (const node of scope.querySelectorAll(selector)) if (mounted.has(node)) nodes.push(node);
      }
      nodes.reverse().forEach(unmountNode);
    };
    const withinRoot = node => root === document
      ? !!(document.documentElement && document.documentElement.contains(node))
      : root === node || !!(root.contains && root.contains(node));
    mountTree(root);
    let observer = null;
    if (observe) {
      observer = new MutationObserver(records => {
        if (!active) return;
        for (const record of records) {
          for (const node of record.removedNodes || []) {
            if (node && !withinRoot(node)) {
              unmountTree(node);
            }
          }
        }
        for (const record of records) {
          for (const node of record.addedNodes || []) if (withinRoot(node)) mountTree(node, true);
        }
      });
      observer.observe(root, {childList: true, subtree: true});
    }
    return {
      refresh: () => { if (active) mountTree(root); return mounted.size; },
      destroy: () => {
        if (!active) return;
        active = false;
        if (observer) observer.disconnect();
        Array.from(mounted.keys()).reverse().forEach(unmountNode);
      },
      get size() { return mounted.size; },
      get active() { return active; }
    };
  }
};
window.luma = luma;
if (document.currentScript && document.currentScript.src.includes("/__luma/")) {
  let last = "";
  setInterval(async () => {
    try {
      const response = await fetch("/__luma/reload", { cache: "no-store" });
      const stamp = await response.text();
      if (last && last !== stamp) location.reload();
      last = stamp;
    } catch (_) {}
  }, 800);
}
})();"""

def _send_http_response(handler, response, method):
    payload = response.body if isinstance(response.body, bytes) else str(response.body).encode("utf-8")
    handler.send_response(response.status)
    handler.send_header("Content-Type", response.content_type)
    if response.status not in {204, 304}:
        handler.send_header("Content-Length", str(len(payload)))
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("X-Frame-Options", "DENY")
    handler.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
    handler.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
    handler.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    for name, value in _response_header_items(response.headers):
        handler.send_header(name, value)
    handler.end_headers()
    if str(method).upper() != "HEAD":
        handler.wfile.write(payload)


def serve(root,host="127.0.0.1",port=3000,dev=False,entry="src/main.luma"):
    app=LumaWebApp(root,entry,dev)
    class Handler(BaseHTTPRequestHandler):
        server_version="LUMA-Web/0.5"
        def handle_request(self):
            length=int(self.headers.get("Content-Length","0") or 0)
            if length>MAX_BODY: response=Response("Request body too large",413); body=b""
            else:
                body=self.rfile.read(length) if length else b""
                response=app.dispatch(self.command,self.path,dict(self.headers.items()),body)
            _send_http_response(self,response,self.command)
        do_GET=handle_request; do_HEAD=handle_request; do_OPTIONS=handle_request
        do_POST=handle_request; do_PUT=handle_request; do_PATCH=handle_request; do_DELETE=handle_request
        def log_message(self,fmt,*args):
            if dev: super().log_message(fmt,*args)
    server=ThreadingHTTPServer((host,port),Handler); server.daemon_threads=True
    print(f"LUMA Web {'development' if dev else 'production'} server")
    print(f"  Local: http://{host}:{server.server_address[1]}")
    print(f"  Root:  {root}")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nStopping LUMA Web...")
    finally: server.server_close()

def init_project(name,destination):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",name): raise ValueError("invalid project name")
    root=Path(destination)/name; root.mkdir(parents=True,exist_ok=False)
    for folder in ("src/routes","src/components","src/styles","public","tests"): (root/folder).mkdir(parents=True,exist_ok=True)
    (root/"luma.lock").write_text('lock-version = 1\nregistry = "https://registry.luma-lang.org"\nproject = "'+name.lower()+'"\n',encoding="utf-8")
    (root/"luma.toml").write_text(f'[project]\nname = "{name.lower()}"\nversion = "1.0.0"\ndescription = "A LUMA Web application"\nentry-point = "src/main.luma"\nrequires-luma = ">=0.5.0"\n',encoding="utf-8")
    (root/"src/main.luma").write_text(
        'function home(request)\n    return page("Welcome to LUMA", element("main", {class: "container"}, [\n        element("h1", {}, ["Hello from LUMA Web"]),\n        element("p", {}, ["Your first LUMA-powered website is running."]),\n        element("a", {href: "/about"}, ["About"])\n    ]))\nend\n\nfunction about(request)\n    return page("About", element("main", {class: "container"}, [element("h1", {}, ["About"]), element("a", {href: "/"}, ["Home"])]))\nend\n\nroute("/", home)\nroute("/about", about)\nstyle(".container", {maxWidth: "48rem", margin: "4rem auto", padding: "2rem", fontFamily: "system-ui"})\n',encoding="utf-8")
    (root/"public/luma.js").write_text(CLIENT_JS,encoding="utf-8")
    (root/"README.md").write_text(f"# {name}\n\nRun luma web dev, luma web build, or luma web start.\n",encoding="utf-8")
    print(f"Created LUMA Web project at {root}")
    print("Next: change into the project directory and run luma web dev.")
    return root

def build_project(root,entry="src/main.luma"):
    app=LumaWebApp(root,entry,False); dist=Path(root)/"dist"
    if dist.exists(): shutil.rmtree(dist)
    dist.mkdir()
    for name in ("luma.toml","luma.lock","src","public"):
        source=Path(root)/name
        if source.is_dir(): shutil.copytree(source,dist/name)
        elif source.is_file(): shutil.copy2(source,dist/name)
    packages=Path(root)/".luma"/"packages"
    if packages.is_dir():
        (dist/".luma").mkdir(exist_ok=True)
        shutil.copytree(packages,dist/".luma"/"packages")
    (dist/".luma-build.json").write_text(json.dumps({"framework":"LUMA Web","version":"0.5.0","entry":entry,"built_at":int(time.time()),"routes":[{"path":r.path,"method":r.method} for r in app.routes]},indent=2),encoding="utf-8")
    print(f"Production build created: {dist}"); print(f"Validated {len(app.routes)} route(s).")
    return dist

def main(argv=None):
    parser=argparse.ArgumentParser(prog="luma web",description="LUMA Web framework"); sub=parser.add_subparsers(dest="command")
    p=sub.add_parser("init"); p.add_argument("name")
    p=sub.add_parser("dev"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=3000); p.add_argument("--entry",default="src/main.luma")
    p=sub.add_parser("build"); p.add_argument("--entry",default="src/main.luma")
    p=sub.add_parser("start"); p.add_argument("--host",default="0.0.0.0"); p.add_argument("--port",type=int,default=3000); p.add_argument("--entry",default="src/main.luma")
    args=parser.parse_args(argv)
    try:
        root=Path.cwd()
        if args.command=="init": init_project(args.name,root)
        elif args.command=="dev": serve(root,args.host,args.port,True,args.entry)
        elif args.command=="build": build_project(root,args.entry)
        elif args.command=="start":
            target=root/"dist" if (root/"dist/luma.toml").exists() else root
            serve(target,args.host,args.port,False,args.entry)
        else: parser.print_help()
        return 0
    except (OSError,ValueError,RuntimeError,LumaError) as exc:
        print(f"luma web: error: {exc}"); return 1

if __name__=="__main__": raise SystemExit(main())
