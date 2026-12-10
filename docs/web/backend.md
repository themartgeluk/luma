# Backend and HTTP

A route handler receives a request object and can return a Page, element tree, Response, or JSON-compatible value. API handlers are registered with api(path, method, handler).

    function hello(request)
        return {message: "Hello from LUMA", method: request.method}
    end

    api("/api/hello", "GET", hello)

Use json(data, status) for JSON responses and respond(body, status, headers, content_type) for explicit response control. Middleware is registered with middleware(handler); middleware receives the request and can return a Response to stop processing.

The framework supports JSON and URL-encoded request bodies, response headers, local redirects and request cookies. CSRF cookies are HttpOnly and SameSite=Strict; set LUMA_SECURE_COOKIES=1 behind HTTPS to add the Secure attribute. Body size is limited to 1 MiB. JSON must decode to an object or array. Multipart uploads are not supported yet. The initial framework uses Python's threaded standard-library HTTP server; use a production reverse proxy or platform ingress for TLS, request limits, process supervision and rate limiting.
