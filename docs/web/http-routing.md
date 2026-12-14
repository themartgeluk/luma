# HTTP routing semantics

LUMA Web routes support GET, HEAD, POST, PUT, PATCH, DELETE, and OPTIONS. Route methods are case-insensitive at request time and are stored in uppercase.

## HEAD

A HEAD request uses an explicitly registered HEAD route when one exists. Otherwise, it falls back to the matching GET route.

The handler receives request.method = "HEAD" and request.route_method identifies the registered handler method. The server sends the same response headers and Content-Length that the handler produced, but it does not send the response body. This also applies to static files.

## OPTIONS

When a path has registered routes but no explicit OPTIONS handler, LUMA Web returns an empty 204 response with an Allow header listing the supported methods. GET routes automatically include HEAD, and every routed path includes OPTIONS.

An explicit OPTIONS route takes precedence over the automatic response.

## Method not allowed

When a path exists but no route matches the requested method, LUMA Web returns HTTP 405 with an Allow header. Unknown paths still return HTTP 404.

For example, a POST request to a path that only has a GET route returns 405, not 404. The method check happens before CSRF validation for a route that does not support the requested method. A matching unsafe route still requires the normal CSRF token.

## Static and internal resources

Static files support GET and HEAD. OPTIONS returns 204 with Allow: GET, HEAD, OPTIONS. Other supported methods return 405. The built-in LUMA Web client script and reload endpoint use the same GET/HEAD/OPTIONS behavior.

## Example

```luma
function home(request)
    return page("Home", element("h1", {}, ["Hello"]))
end

function health_options(request)
    return json({methods: ["GET", "HEAD", "OPTIONS"]})
end

route("/home", home)
route("/health", "GET", home)
route("/health", "OPTIONS", health_options)
```

See [HTTP requests and request data](http-requests.md) and [HTTP responses and headers](http-responses.md) for request fields and response construction.
