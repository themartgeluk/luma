# LUMA Server

LUMA Server is an HTTP backend runtime using the existing LUMA interpreter. It
provides JSON routes, middleware, bounded request bodies, static files, a health
endpoint, request IDs, Python logging and SQLite access through the existing adapter.

## Quick start

    luma server init my-api
    cd my-api
    cp .env.example .env
    luma server dev

Development binds to 127.0.0.1. Production run defaults to 0.0.0.0; set
LUMA_HOST, LUMA_PORT and LUMA_LOG_LEVEL explicitly.

## Routes

    function get_user(request)
        return {id: request.params.id, search: request.query.q}
    end

    function create_user(request)
        return respond({created: true, user: request.json}, 201,
            {Location: "/users/1"})
    end

    route("GET", "/users/{id}", get_user)
    route("POST", "/users", create_user)

Handlers receive one request object with id, method, path, params, query,
query_all, headers, cookies, json, form, body and remote. Header keys are
lower-case. Returning an object/list serializes JSON. respond(body, status,
headers) sets an explicit status and response headers.

Supported methods: GET, POST, PUT, PATCH, DELETE, HEAD and OPTIONS. HEAD uses
the GET route. OPTIONS returns Allow when the path exists.

## Request limits and static assets

JSON objects/arrays, URL-encoded forms and text/plain bodies are parsed.
Default body limit is 1 MiB (hard-capped at 16 MiB). Unsupported content types
return 415; malformed bodies return 400. Multipart uploads are not implemented.
Files in public/ are served with path confinement and MIME detection.
The /health endpoint returns a minimal health response.

## Middleware

Register middleware before routes with middleware(function_name). Middleware
runs in registration order. Return respond(...) to short-circuit; return nil
to continue. Exceptions are logged server-side and become a generic 500.
Never log request bodies, credentials, cookies or secrets.

## SQLite

The existing sqlite(path) adapter is available in handlers. Database paths are
confined to the project root. Use parameterized values:

    let db = sqlite("data/app.db")
    let result = db.execute("SELECT id, name FROM users WHERE email = ?", [email])

db.execute(sql, params) returns rows, rowcount and lastrowid. SQL identifiers
must be fixed by the application; never interpolate untrusted identifiers or
SQL fragments. PostgreSQL, ORM models, migrations and transaction blocks are
not part of this release.

## Concurrency and async

Socket handling uses ThreadingHTTPServer, so connections can be accepted and
read concurrently. The interpreter and mutable environments are protected by
a lock; LUMA handler execution is serialized. CPU-heavy or blocking LUMA
handlers therefore delay other handlers. LUMA does not yet have async/await,
task cancellation, background jobs or timers.

## Security and production

The server limits request sizes, rejects malformed JSON, confines static paths,
uses parameterized SQLite values, adds request IDs and baseline security
headers, and hides exception details from clients. Bind locally for development.
For public deployment, terminate TLS at a trusted reverse proxy and configure
firewalling, timeouts and secret rotation. Do not expose the development server
directly to the internet.

Sessions, password hashing/auth flows, CSRF integration for API clients,
WebSockets, multipart uploads, PostgreSQL and serverless adapters are not
implemented. This is a synchronous HTTP foundation, not an async runtime.

## CLI and deployment

- luma server init NAME creates a starter project and .env.example.
- luma server dev runs locally.
- luma server run starts a production-bound process.
- luma server build validates routes and copies source/public assets to dist/.
- luma server test runs the Python unittest suite.

The build is a validated source bundle, not a native executable or container
image. Compatible Linux containers can run the Python package; no provider-
specific deployment target is certified.
