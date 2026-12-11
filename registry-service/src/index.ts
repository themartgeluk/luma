export interface Env {
  DB: D1Database;
  PACKAGES: R2Bucket;
  REGISTRY_ADMIN_TOKEN: string;
  REGISTRY_ORIGIN?: string;
}

const MAX_ARCHIVE_BYTES = 50 * 1024 * 1024;
const NAME = /^[a-z][a-z0-9_-]{0,63}$/;
const VERSION = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const CATEGORIES = new Set([
  "web-development", "databases", "networking", "graphics", "game-development",
  "desktop-applications", "ai-machine-learning", "automation", "developer-tools",
  "file-processing", "utilities"
]);

function json(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), { status, headers: {
    "content-type": "application/json; charset=utf-8",
    "cache-control": status === 200 ? "public, max-age=30" : "no-store",
    "x-content-type-options": "nosniff"
  }});
}
function error(message: string, status: number): Response { return json({ error: message }, status); }
function validText(value: unknown, max: number): value is string {
  return typeof value === "string" && value.trim().length > 0 && value.length <= max;
}
function validPluginMetadata(value: unknown): boolean {
  if (value === undefined || value === null) return true;
  if (typeof value !== "object" || Array.isArray(value)) return false;
  const plugin = value as Record<string, unknown>;
  const allowed = new Set(["api-version", "kind", "entry-point", "requires-luma", "permissions", "capabilities"]);
  const required = ["api-version", "kind", "entry-point"];
  if (Object.keys(plugin).some(key => !allowed.has(key))) return false;
  if (required.some(key => !(key in plugin))) return false;
  if (plugin["api-version"] !== "1") return false;
  if (!["runtime", "compiler", "ide", "tooling", "native"].includes(String(plugin.kind))) return false;
  if (typeof plugin["entry-point"] !== "string") return false;
  const entry = plugin["entry-point"];
  if (!entry || entry.startsWith("/") || entry.includes("\\") ||
      entry.split("/").some(part => !part || part === "." || part === "..") ||
      entry.split("/")[0].includes(":")) return false;
  if (plugin["requires-luma"] !== undefined) {
    if (typeof plugin["requires-luma"] !== "string" || !plugin["requires-luma"].trim()) return false;
    const validRange = plugin["requires-luma"].split(",").every(term => {
      const trimmed = term.trim();
      if (trimmed === "*") return true;
      const match = trimmed.match(/^(?:>=|<=|>|<|=|\^|~)?\s*(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/);
      return !!match;
    });
    if (!validRange) return false;
  }
  for (const field of ["permissions", "capabilities"] as const) {
    const values = plugin[field];
    if (values === undefined) continue;
    if (!Array.isArray(values) || values.length > 32) return false;
    if (!values.every(item => typeof item === "string" &&
      item.length <= 80 && /^[a-z][a-z0-9]*(?:[._-][a-z0-9]+)*$/.test(item))) return false;
    if (new Set(values).size !== values.length) return false;
  }
  return true;
}
function decodeBase64(value: string): Uint8Array | null {
  try {
    const binary = atob(value);
    if (binary.length > MAX_ARCHIVE_BYTES) return null;
    const out = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) out[i] = binary.charCodeAt(i);
    return out;
  } catch { return null; }
}
async function sha256(data: Uint8Array): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(digest)].map(x => x.toString(16).padStart(2, "0")).join("");
}
async function tokenHash(token: string): Promise<string> {
  return sha256(new TextEncoder().encode(token));
}
async function publisher(request: Request, env: Env) {
  const token = request.headers.get("authorization")?.replace(/^Bearer\s+/i, "");
  if (!token || token.length < 24) return null;
  const hash = await tokenHash(token);
  return env.DB.prepare("SELECT id, username FROM publishers WHERE token_hash = ? AND revoked_at IS NULL")
    .bind(hash).first<{id: number; username: string}>();
}
async function requirePublisher(request: Request, env: Env) {
  const user = await publisher(request, env);
  return user;
}
async function packageJson(env: Env, name: string) {
  const row = await env.DB.prepare("SELECT name, description, category, keywords, repository, documentation, plugin_metadata, created_at, updated_at, downloads FROM packages WHERE name = ?")
    .bind(name).first<any>();
  if (!row) return null;
  const versions = await env.DB.prepare("SELECT version, sha256, dependencies, release_notes, published_at, publisher FROM versions WHERE package_name = ? ORDER BY published_at DESC")
    .bind(name).all<any>();
  const owners = await env.DB.prepare("SELECT publisher FROM package_owners WHERE package_name = ? ORDER BY publisher")
    .bind(name).all<{publisher: string}>();
  return { ...row, keywords: JSON.parse(row.keywords || "[]"), plugin: row.plugin_metadata ? JSON.parse(row.plugin_metadata) : null, versions: versions.results.map(v => ({
    ...v, dependencies: JSON.parse(v.dependencies || "{}"),
    archive: `packages/${name}/${v.version}.tar.gz`
  })), owners: owners.results.map(x => x.publisher) };
}
async function handle(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const path = url.pathname;

  if (request.method === "GET" && path === "/health") return json({ status: "ok", service: "luma-registry" });
  if (request.method === "GET" && (path === "/api/v1/search" || path === "/index/search.json")) {
    const query = (url.searchParams.get("q") || url.searchParams.get("query") || "").trim().slice(0, 100);
    const category = url.searchParams.get("category");
    const limit = Math.min(50, Math.max(1, Number(url.searchParams.get("limit") || 20)));
    const sql = `SELECT p.name, p.description, p.category, p.keywords, p.downloads, p.updated_at,
      (SELECT version FROM versions v WHERE v.package_name = p.name ORDER BY v.published_at DESC LIMIT 1) AS latest_version
      FROM packages p WHERE (? = '' OR p.name LIKE '%' || ? || '%' OR p.description LIKE '%' || ? || '%' OR p.keywords LIKE '%' || ? || '%')
      AND (? IS NULL OR p.category = ?) ORDER BY p.downloads DESC, p.updated_at DESC LIMIT ?`;
    const result = await env.DB.prepare(sql).bind(query, query, query, query, category, category, limit).all<any>();
    const packages = result.results.map(x => ({ ...x, keywords: JSON.parse(x.keywords || "[]") }));
    return path === "/index/search.json" ? json(packages) : json({ packages });
  }

  const packageMatch = path.match(/^\/(?:api\/v1\/packages\/|index\/)([a-z][a-z0-9_-]{0,63})(?:\.json)?$/);
  if (request.method === "GET" && packageMatch) {
    const data = await packageJson(env, packageMatch[1]);
    return data ? json(data) : error("Package not found", 404);
  }

  const archiveMatch = path.match(/^\/packages\/([a-z][a-z0-9_-]{0,63})\/(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\.tar\.gz$/);
  if (request.method === "GET" && archiveMatch) {
    const key = `packages/${archiveMatch[1]}/${archiveMatch[2]}.${archiveMatch[3]}.${archiveMatch[4]}.tar.gz`;
    const object = await env.PACKAGES.get(key);
    if (!object) return error("Package archive not found", 404);
    await env.DB.prepare("UPDATE packages SET downloads = downloads + 1 WHERE name = ?").bind(archiveMatch[1]).run();
    return new Response(object.body, { headers: {
      "content-type": "application/gzip", "content-length": String(object.size),
      "cache-control": "public, max-age=31536000, immutable",
      "etag": object.httpEtag, "x-content-type-options": "nosniff"
    }});
  }

  if (request.method === "POST" && path === "/api/v1/admin/publishers") {
    const supplied = request.headers.get("authorization")?.replace(/^Bearer\\s+/i, "") || "";
    if (!env.REGISTRY_ADMIN_TOKEN || supplied !== env.REGISTRY_ADMIN_TOKEN) return error("Administrator authentication required", 401);
    let body: any;
    try { body = await request.json(); } catch { return error("Expected a JSON request body", 400); }
    if (!/^[a-zA-Z0-9_-]{2,40}$/.test(body?.username || "")) return error("Invalid publisher username", 400);
    const tokenBytes = crypto.getRandomValues(new Uint8Array(32));
    const token = [...tokenBytes].map(x => x.toString(16).padStart(2, "0")).join("");
    const now = new Date().toISOString();
    try {
      await env.DB.prepare("INSERT INTO publishers (username, token_hash, created_at) VALUES (?, ?, ?)")
        .bind(body.username, await tokenHash(token), now).run();
    } catch { return error("Publisher already exists or could not be created", 409); }
    return json({ username: body.username, token, warning: "Store this token now. It cannot be retrieved again." }, 201);
  }

  if (request.method === "GET" && path === "/api/v1/whoami") {
    const user = await requirePublisher(request, env);
    return user ? json({ username: user.username }) : error("Authentication required", 401);
  }
  if (request.method === "GET" && path === "/api/v1/owners") {
    const name = url.searchParams.get("package");
    if (!name || !NAME.test(name)) return error("A valid package query is required", 400);
    const rows = await env.DB.prepare("SELECT publisher FROM package_owners WHERE package_name = ? ORDER BY publisher").bind(name).all<{publisher: string}>();
    return json({ package: name, owners: rows.results.map(x => x.publisher) });
  }

  if (request.method === "POST" && path === "/api/v1/publish") {
    const user = await requirePublisher(request, env);
    if (!user) return error("A valid publisher token is required", 401);
    const length = Number(request.headers.get("content-length") || 0);
    if (length > MAX_ARCHIVE_BYTES * 1.4) return error("Publish request exceeds the 50 MiB archive limit", 413);
    let body: any;
    try {
      const raw = await request.arrayBuffer();
      if (raw.byteLength > MAX_ARCHIVE_BYTES * 1.4) return error("Publish request exceeds the 50 MiB archive limit", 413);
      body = JSON.parse(new TextDecoder().decode(raw));
    } catch { return error("Expected a bounded JSON request body", 400); }
    const meta = body?.metadata;
    if (!meta || !NAME.test(meta.name || "") || !VERSION.test(meta.version || "")) return error("Invalid package name or semantic version", 400);
    if (!validText(meta.description, 500)) return error("Package description is required (max 500 characters)", 400);
    if (!CATEGORIES.has(meta.category || "utilities")) return error("Unknown package category", 400);
    if (!validPluginMetadata(meta.plugin)) return error("Invalid plugin metadata", 400);
    if (!meta.dependencies || typeof meta.dependencies !== "object" || Array.isArray(meta.dependencies)) return error("Dependencies must be an object", 400);
    for (const [dep, range] of Object.entries(meta.dependencies)) {
      if (!NAME.test(dep) || typeof range !== "string" || range.length > 100) return error("Invalid dependency declaration", 400);
    }
    const archive = typeof body.archive_base64 === "string" ? decodeBase64(body.archive_base64) : null;
    if (!archive || archive.length < 10 || archive[0] !== 0x1f || archive[1] !== 0x8b) return error("Archive must be a valid-size gzip tarball", 400);
    const digest = await sha256(archive);
    const key = `packages/${meta.name}/${meta.version}.tar.gz`;
    const exists = await env.DB.prepare("SELECT version FROM versions WHERE package_name = ? AND version = ?").bind(meta.name, meta.version).first();
    if (exists) return error("Published package versions are immutable", 409);
    const existing = await env.DB.prepare("SELECT name FROM packages WHERE name = ?").bind(meta.name).first();
    if (existing) {
      const owner = await env.DB.prepare("SELECT publisher FROM package_owners WHERE package_name = ? AND publisher = ?").bind(meta.name, user.username).first();
      if (!owner) return error("Only package owners may publish new versions", 403);
    }
    await env.PACKAGES.put(key, archive, { httpMetadata: { contentType: "application/gzip" }, customMetadata: { sha256: digest, publisher: user.username } });
    const now = new Date().toISOString();
    const statements = [
      env.DB.prepare(`INSERT INTO packages (name, description, category, keywords, repository, documentation, plugin_metadata, downloads, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
        ON CONFLICT(name) DO UPDATE SET description=excluded.description, category=excluded.category,
        keywords=excluded.keywords, repository=excluded.repository, documentation=excluded.documentation, plugin_metadata=excluded.plugin_metadata, updated_at=excluded.updated_at`)
        .bind(meta.name, meta.description, meta.category || "utilities", JSON.stringify(Array.isArray(meta.keywords) ? meta.keywords.slice(0, 20) : []),
          typeof meta.repository === "string" ? meta.repository.slice(0, 300) : null,
          typeof meta.documentation === "string" ? meta.documentation.slice(0, 300) : null,
          meta.plugin && typeof meta.plugin === "object" ? JSON.stringify(meta.plugin) : null, now, now),
      env.DB.prepare("INSERT INTO versions (package_name, version, sha256, dependencies, release_notes, publisher, published_at) VALUES (?, ?, ?, ?, ?, ?, ?)")
        .bind(meta.name, meta.version, digest, JSON.stringify(meta.dependencies), typeof meta.release_notes === "string" ? meta.release_notes.slice(0, 4000) : "", user.username, now),
      env.DB.prepare("INSERT OR IGNORE INTO package_owners (package_name, publisher, added_at) VALUES (?, ?, ?)")
        .bind(meta.name, user.username, now)
    ];
    await env.DB.batch(statements);
    return json({ published: true, name: meta.name, version: meta.version, sha256: digest, publisher: user.username }, 201);
  }
  return error("Not found", 404);
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const origin = request.headers.get("origin");
    const headers = new Headers();
    headers.set("access-control-allow-methods", "GET, POST, OPTIONS");
    headers.set("access-control-allow-headers", "authorization, content-type");
    headers.set("vary", "origin");
    if (origin && env.REGISTRY_ORIGIN && origin === env.REGISTRY_ORIGIN) headers.set("access-control-allow-origin", origin);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers });
    try {
      const response = await handle(request, env);
      headers.forEach((v, k) => response.headers.set(k, v));
      return response;
    } catch (err) {
      return error("Registry request failed", 500);
    }
  }
};
