# HTTP cookies

LUMA Web provides two helpers that build validated Set-Cookie header values. They return strings; pass those strings through the response headers object.

## Set a cookie

Use **cookie(name, value, options)**:

```luma
function login(request)
    let session_id = "generated-session-token"
    return respond("Signed in", 200, {
        "Set-Cookie": cookie("session", session_id, {
            path: "/",
            max_age: 3600,
            secure: true,
            http_only: true,
            same_site: "Lax"
        })
    })
end

route("/login", login)
```

The options object supports:

| Option | Default | Description |
| --- | --- | --- |
| **path** | / | Local absolute cookie path. |
| **domain** | omitted | Optional DNS domain attribute. |
| **max_age** | omitted | Integer lifetime in seconds. |
| **expires** | omitted | HTTP-date string; normalized to GMT. |
| **secure** | false | Restrict the cookie to secure transport. |
| **http_only** | false | Prevent browser JavaScript access. |
| **same_site** | omitted | Strict, Lax, or None. |

Cookie names and values are validated. Values containing spaces, separators, control characters, or non-ASCII characters must be encoded by the application before being passed to the helper. The helper does not silently rewrite cookie values.

SameSite=None requires secure: true. Cookie names beginning with __Secure- require Secure. Names beginning with __Host- require Secure, path set to /, and no Domain attribute.

## Delete a cookie

Use **delete_cookie(name, options)** with the same path/domain scope used when setting the cookie:

```luma
function logout(request)
    return respond("Signed out", 200, {
        "Set-Cookie": delete_cookie("session", {
            path: "/",
            secure: true,
            http_only: true,
            same_site: "Lax"
        })
    })
end

route("/logout", logout)
```

The helper sets an empty value, Max-Age=0, and an expiry date in the past. Cookie deletion only works when the path and domain scope match the cookie being removed.

## Security notes

- Generate unpredictable session identifiers on the server; do not use user names or sequential IDs as session tokens.
- Use secure: true for production session cookies served over HTTPS.
- Use http_only: true for session identifiers.
- Choose a SameSite policy that matches the application's navigation and sign-in flows.
- Do not store passwords, API keys, or other secrets directly in browser cookies.
- The helpers build header values; they do not create a session store or authenticate a request automatically.

## Related references

- HTTP requests and request data (http-requests.md)
- HTTP responses and headers (http-responses.md)
- LUMA Web overview (overview.md)
