# Static asset caching

LUMA Web adds cache validators to files served from the project's public directory.

## Response headers

Successful static-file responses include:

- ETag: a strong SHA-256 entity tag calculated from the file bytes.
- Last-Modified: the file's modification time formatted as an HTTP date.
- Cache-Control: public, max-age=3600.

The ETag changes when the file contents change. Last-Modified is included as a date-based validator.

## Conditional requests

For GET and HEAD requests, LUMA Web evaluates conditional headers:

1. If-None-Match takes precedence. It supports exact entity tags, weak tags for GET/HEAD revalidation, and the wildcard.
2. If-None-Match is absent, If-Modified-Since is checked against the file modification time.
3. A matching validator returns HTTP 304 Not Modified with an empty body and the cache validator headers.
4. A non-matching validator returns the normal HTTP 200 response.

Malformed If-Modified-Since dates are ignored. If-None-Match takes precedence even when its value does not match; the server does not fall back to If-Modified-Since in that case.

HEAD requests use the same validators as GET. A normal HEAD response includes the representation's Content-Length but omits the body. A 304 response omits Content-Length.

## Scope

These validators apply to static files under public/. They do not automatically cache dynamic route responses or API responses. Static path traversal protection remains in place.
