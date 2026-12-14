# HTTP responses and headers

LUMA Web route handlers can return a `Response` value to control the HTTP status, body, content type, and application response headers.

## Create a response

Use `respond(body, status, headers, content_type)`:

```luma
function created(request)
    return respond(
        "{\"created\": true}",
        201,
        {"Location": "/items/42", "Cache-Control": "no-store"},
        "application/json; charset=utf-8"
    )
end

api("/api/items", "POST", created)
```

All arguments are optional. Defaults are an empty body, status `200`, no custom headers, and `text/html; charset=utf-8` content type.

For JSON APIs, `json(data, status)` serializes a LUMA value and sets the JSON content type:

```luma
function health(request)
    return json({ok: true, service: "catalog"})
end

api("/api/health", "GET", health)
```

For redirects, use `redirect(path, status)`. Redirect destinations must be local absolute paths; protocol-relative and external destinations are rejected.

## Status codes

Status codes must be integers from `200` through `599`. Booleans, strings, floating-point values, informational statuses, and out-of-range values are rejected.

Responses with status `204`, `205`, or `304` must have an empty body.

## Response headers

Custom headers must be supplied as an object whose keys are valid HTTP header names and whose values are strings.

- Header names are case-insensitive for validation.
- Header values cannot contain line breaks, NUL, DEL, or unsupported control characters. Horizontal tabs are allowed.
- Header names are limited to 256 characters.
- Header values are limited to 8,192 characters and must fit the HTTP header character range.
- A response can contain at most 100 custom headers.
- Content types must be non-empty, contain no control characters, and be no longer than 512 characters.

For example, a response may set a cache policy or a cookie:

```luma
function session(request)
    return respond("Session created", 200, {
        "Cache-Control": "no-store",
        "Set-Cookie": "session=example; Path=/; HttpOnly; SameSite=Lax"
    })
end

route("/session", session)
```

Cookie values are application data: generate unpredictable session tokens, set appropriate cookie attributes, and never put secrets in URLs.

## Headers managed by the server

Applications cannot override headers that LUMA Web must control. This includes:

- `Content-Type`, `Content-Length`, and `Transfer-Encoding`
- `Connection`, `Keep-Alive`, `TE`, `Trailer`, `Upgrade`, `Date`, and `Server`
- `X-Content-Type-Options`, `X-Frame-Options`, and `Referrer-Policy`
- `Content-Security-Policy` and `Permissions-Policy`

Set the response content type through the fourth `respond` argument instead of a `Content-Type` entry in the headers object. The server calculates the content length and applies its baseline security headers.

## Error behavior

Invalid response metadata raises a validation error. In development mode, LUMA Web includes the error detail in its internal-error response; production mode returns a generic internal-server-error body. Validate response construction during development and in automated tests.

## Related references

- [LUMA Web overview](overview.md)
- [Browser runtime](browser-runtime.md)
- [Page document options](page-document-options.md)

## Multiple cookies

A response can send multiple cookies by using a list or tuple as the Set-Cookie value. LUMA Web sends each item as a separate header, preserving order:

```luma
function preferences(request)
    return respond("Saved", 200, {
        "Set-Cookie": [
            cookie("session", "session-token", {secure: true, http_only: true, same_site: "Lax"}),
            cookie("theme", "dark", {path: "/", same_site: "Lax"})
        ]
    })
end

route("/preferences", preferences)
```

Only Set-Cookie accepts a list or tuple. Other response header values must remain strings. A response may contain at most 20 Set-Cookie values, with a combined value limit of 16 KiB; every individual value is validated using the normal response-header rules. GET responses also receive the framework's CSRF cookie; it is appended to application cookies and counts toward the same limits.

## No-content response headers

The HTTP server omits Content-Length for 204 and 304 responses. For HEAD responses with a representation body, it preserves the representation Content-Length while suppressing the body bytes.
