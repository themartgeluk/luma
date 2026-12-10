from __future__ import annotations
import argparse, json, logging, mimetypes, os, re, shutil, threading, time, urllib.parse
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .cli import compile_source
from .interpreter import Interpreter
from .runtime import NativeFunction
from .web import Database, make_route

MAX_BODY = 1_048_576
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}

@dataclass
class ServerResponse:
    body: object = ""
    status: int = 200
    headers: dict = field(default_factory=dict)
    content_type: str = "application/json; charset=utf-8"

@dataclass
class ServerRoute:
    method: str
    path: str
    handler: object
    pattern: object
    names: list

class LumaServerApp:
    """Threaded socket I/O with serialized access to the synchronous interpreter."""
    def __init__(self, root, entry="src/main.luma", max_body=MAX_BODY, logger=None):
        self.root = Path(root).resolve()
        self.entry = entry
        self.max_body = min(max(int(max_body), 1), 16 * 1024 * 1024)
        self.logger = logger or logging.getLogger("luma.server")
        self.lock = threading.RLock()
        self.routes, self.middleware = [], []
        self._load()

    def _load(self):
        path = (self.root / self.entry).resolve()
        try: path.relative_to(self.root)
        except ValueError: raise ValueError("entry point must stay inside the project directory")
        source = path.read_text(encoding="utf-8")
        interp = Interpreter(source=source, filename=str(path))
        routes, middleware = [], []
        def route(*args):
            if len(args) == 2: method, route_path, handler = "GET", args[0], args[1]
            elif len(args) == 3: method, route_path, handler = args
            else: raise ValueError("route expects (path, handler) or (method, path, handler)")
            method, route_path = str(method).upper(), str(route_path)
            if method not in METHODS: raise ValueError("unsupported HTTP method")
            pattern, names = make_route(route_path)
            if any(r.method == method and r.path == route_path for r in routes):
                raise ValueError("duplicate route: " + method + " " + route_path)
            routes.append(ServerRoute(method, route_path, handler, pattern, names))
        def respond(body=None, status=200, headers=None):
            return ServerResponse(body, int(status), dict(headers or {}))
        def env(key, default=None): return os.environ.get(str(key), default)
        builtins = {
            "route": NativeFunction("route", route, 2, 3),
            "middleware": NativeFunction("middleware", lambda fn: middleware.append(fn), 1, 1),
            "respond": NativeFunction("respond", respond, 0, 3),
            "json": NativeFunction("json", respond, 1, 3),
            "sqlite": NativeFunction("sqlite", lambda p: Database(p, self.root), 1, 1),
            "env": NativeFunction("env", env, 1, 2),
        }
        for name, value in builtins.items(): interp.globals.define(name, value, True)
        interp.run(compile_source(source, str(path)))
        self.interpreter, self.routes, self.middleware = interp, routes, middleware

    def _static(self, path):
        base = (self.root / "public").resolve()
        target = (base / path.lstrip("/")).resolve()
        try: target.relative_to(base)
        except ValueError: return ServerResponse({"error": "Not found"}, 404)
        if not target.is_file(): return None
        data = target.read_bytes()
        kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return ServerResponse(data, 200, {"Cache-Control": "public, max-age=3600"},
                              kind + ("; charset=utf-8" if kind.startswith("text/") else ""))

    def _finish(self, response, request_id):
        response.headers.setdefault("X-Request-ID", request_id)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if isinstance(response.body, (dict, list)):
            response.body = json.dumps(response.body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            response.content_type = "application/json; charset=utf-8"
        elif isinstance(response.body, bytes):
            pass
        else:
            response.body = str(response.body if response.body is not None else "").encode("utf-8")
            if response.content_type == "application/json; charset=utf-8":
                response.content_type = "text/plain; charset=utf-8"
        return response

    def dispatch(self, method, target, headers=None, body=b""):
        method = method.upper()
        headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        request_id = headers.get("x-request-id", "")
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", request_id):
            import secrets
            request_id = secrets.token_hex(12)
        started = time.perf_counter()
        response = None
        try:
            if method not in METHODS:
                response = ServerResponse({"error": "Method not allowed"}, 405, {"Allow": ", ".join(sorted(METHODS))})
                return self._finish(response, request_id)
            if len(body) > self.max_body:
                response = ServerResponse({"error": "Request body too large"}, 413)
                return self._finish(response, request_id)
            parsed = urllib.parse.urlsplit(target)
            path = urllib.parse.unquote(parsed.path)
            if "\x00" in path:
                response = ServerResponse({"error": "Invalid path"}, 400)
                return self._finish(response, request_id)
            if path == "/health":
                response = ServerResponse({"status": "ok"}, 200, {"Cache-Control": "no-store"})
                return self._finish(response, request_id)
            if method in {"GET", "HEAD"}:
                static = self._static(path)
                if static is not None:
                    response = static
                    return self._finish(response, request_id)
            query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
            ctype = headers.get("content-type", "").split(";", 1)[0].strip().lower()
            payload, form = None, {}
            if body:
                try:
                    if ctype == "application/json":
                        payload = json.loads(body.decode("utf-8"))
                        if not isinstance(payload, (dict, list)): raise ValueError()
                    elif ctype == "application/x-www-form-urlencoded":
                        form = {k: v[-1] for k, v in urllib.parse.parse_qs(body.decode("utf-8"), keep_blank_values=True).items()}
                    elif ctype == "text/plain": payload = body.decode("utf-8")
                    else:
                        response = ServerResponse({"error": "Unsupported media type"}, 415)
                        return self._finish(response, request_id)
                except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
                    response = ServerResponse({"error": "Malformed request body"}, 400)
                    return self._finish(response, request_id)
            cookies = {}
            for pair in headers.get("cookie", "").split(";"):
                if "=" in pair:
                    key, value = pair.strip().split("=", 1)
                    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key): cookies[key] = value
            matched, params = None, {}
            for item in self.routes:
                if item.method != (("GET" if method == "HEAD" else method)):
                    continue
                match = item.pattern.fullmatch(path)
                if match:
                    matched = item
                    params = {k: urllib.parse.unquote(v) for k, v in match.groupdict().items()}
                    break
            if matched is None:
                allow = sorted({r.method for r in self.routes if r.pattern.fullmatch(path)})
                if method == "OPTIONS" and allow:
                    response = ServerResponse("", 204, {"Allow": ", ".join(allow + ["OPTIONS"])})
                else: response = ServerResponse({"error": "Not found"}, 404)
                return self._finish(response, request_id)
            request = {
                "id": request_id, "method": method, "path": path, "params": params,
                "query": {k: v[-1] for k, v in query.items()}, "query_all": query,
                "headers": headers, "cookies": cookies, "json": payload, "form": form,
                "body": payload if isinstance(payload, str) else body.decode("utf-8", "replace"),
                "remote": None,
            }
            with self.lock:
                for fn in self.middleware:
                    result = self.interpreter.invoke_luma(fn, [request])
                    if isinstance(result, ServerResponse):
                        response = result
                        break
                if response is None:
                    result = self.interpreter.invoke_luma(matched.handler, [request])
                    response = result if isinstance(result, ServerResponse) else ServerResponse(result)
        except Exception:
            self.logger.exception("request failed", extra={"request_id": request_id})
            response = ServerResponse({"error": "Internal server error", "request_id": request_id}, 500)
        finally:
            elapsed = round((time.perf_counter() - started) * 1000, 3)
            self.logger.info("http_request", extra={"request_id": request_id, "method": method,
                "path": urllib.parse.urlsplit(target).path, "status": response.status if response else 500,
                "duration_ms": elapsed})
        response.headers.setdefault("X-Request-ID", request_id)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if isinstance(response.body, (dict, list)):
            data = json.dumps(response.body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            response.content_type = "application/json; charset=utf-8"
        elif isinstance(response.body, bytes): data = response.body
        else:
            data = str(response.body if response.body is not None else "").encode("utf-8")
            if response.content_type == "application/json; charset=utf-8":
                response.content_type = "text/plain; charset=utf-8"
        response.body = data
        return self._finish(response, request_id)

class _HTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

def serve(root, host="127.0.0.1", port=3000, entry="src/main.luma", max_body=MAX_BODY):
    app = LumaServerApp(root, entry, max_body=max_body)
    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "LUMA-Server", ""
        def handle_request(self):
            try: length = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError: self.send_error(400); return
            if length < 0 or length > app.max_body: self.send_error(413); return
            body = self.rfile.read(length) if length else b""
            result = app.dispatch(self.command, self.path, dict(self.headers.items()), body)
            payload = result.body if isinstance(result.body, bytes) else str(result.body).encode()
            self.send_response(result.status)
            self.send_header("Content-Type", result.content_type)
            self.send_header("Content-Length", str(len(payload)))
            for key, value in result.headers.items(): self.send_header(key, str(value))
            self.end_headers()
            if self.command != "HEAD" and payload: self.wfile.write(payload)
        do_GET = handle_request
        do_POST = handle_request
        do_PUT = handle_request
        do_PATCH = handle_request
        do_DELETE = handle_request
        do_HEAD = handle_request
        do_OPTIONS = handle_request
        def log_message(self, fmt, *args): logging.getLogger("luma.server.http").debug(fmt, *args)
    server = _HTTPServer((host, int(port)), Handler)
    logging.basicConfig(level=os.environ.get("LUMA_LOG_LEVEL", "INFO").upper(),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    print(f"LUMA Server listening on http://{host}:{server.server_address[1]}")
    try: server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt: print("\nLUMA Server shutting down...")
    finally: server.shutdown(); server.server_close()

def init_project(name, destination):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name): raise ValueError("invalid project name")
    root = Path(destination) / name
    root.mkdir(parents=True, exist_ok=False)
    for folder in ("src", "tests", "public"): (root / folder).mkdir()
    (root / ".env.example").write_text("LUMA_ENV=development\nLUMA_HOST=127.0.0.1\nLUMA_PORT=3000\nLUMA_LOG_LEVEL=INFO\n", encoding="utf-8")
    (root / "luma.toml").write_text(f'[project]\nname = "{name.lower()}"\nversion = "1.0.0"\ndescription = "A LUMA Server application"\nentry-point = "src/main.luma"\n', encoding="utf-8")
    (root / "src/main.luma").write_text('function home(request)\n    return {message: "Welcome to LUMA Server", environment: env("LUMA_ENV", "development")}\nend\n\nroute("GET", "/", home)\n', encoding="utf-8")
    (root / "README.md").write_text(f"# {name}\n\nRun luma server dev for local development and luma server build to validate the production bundle.\n", encoding="utf-8")
    return root

def build_project(root, entry="src/main.luma"):
    app = LumaServerApp(root, entry)
    root = Path(root)
    dist = root / "dist"
    if dist.exists(): shutil.rmtree(dist)
    dist.mkdir()
    for name in ("luma.toml", "src", "public", ".env.example"):
        source = root / name
        if source.is_dir(): shutil.copytree(source, dist / name)
        elif source.is_file(): shutil.copy2(source, dist / name)
    (dist / ".luma-server-build.json").write_text(json.dumps({
        "framework": "LUMA Server", "entry": entry,
        "routes": [{"method": r.method, "path": r.path} for r in app.routes]}, indent=2), encoding="utf-8")
    return dist

def _load_env_file(path):
    path = Path(path)
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ.setdefault(key, value)

def main(argv=None):
    parser = argparse.ArgumentParser(prog="luma server", description="LUMA Server backend framework")
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("init"); p.add_argument("name")
    for command in ("dev", "run"):
        p = sub.add_parser(command); p.add_argument("--host"); p.add_argument("--port", type=int); p.add_argument("--entry", default="src/main.luma")
    p = sub.add_parser("build"); p.add_argument("--entry", default="src/main.luma")
    p = sub.add_parser("test"); p.add_argument("pattern", nargs="?", default="test*.py")
    args = parser.parse_args(argv)
    try:
        root = Path.cwd()
        if args.command == "init":
            project = init_project(args.name, root); print(f"Created LUMA Server project: {project}")
        elif args.command in ("dev", "run"):
            _load_env_file(root / ".env")
            host = args.host or os.environ.get("LUMA_HOST", "127.0.0.1" if args.command == "dev" else "0.0.0.0")
            port = args.port or int(os.environ.get("LUMA_PORT", "3000"))
            serve(root, host, port, args.entry)
        elif args.command == "build":
            print(f"Validated production bundle: {build_project(root, args.entry)}")
        elif args.command == "test":
            import subprocess, sys
            return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", args.pattern, "-v"]).returncode
        else: parser.print_help()
        return 0
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"luma server: error: {exc}"); return 1

if __name__ == "__main__": raise SystemExit(main())
