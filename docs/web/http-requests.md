# HTTP requests and request data

Every LUMA Web route handler receives a request object. The object contains parsed request data and route metadata.

## Request fields

| Field | Description |
| --- | --- |
| `method` | HTTP method, such as `GET` or `POST`. |
| `path` | Decoded URL path for the current request. |
| `route` | Registered route pattern that matched the request, including parameter placeholders. |
| `route_method` | Method of the registered handler. For a HEAD request falling back to GET, this is GET while `method` remains HEAD. |
| `is_api` | Whether the matched route was registered with `api(...)`. |
| `params` | Named path parameters. |
| `query` | Query parameters as a key/value object. Repeated keys retain the final value for compatibility. |
| `query_all` | Query parameters as arrays, preserving every value in request order. |
| `headers` | Original request headers as received by the server. |
| `headers_normalized` | A copy of request headers with lowercase names for case-insensitive lookup. |
| `cookies` | Parsed request cookies. |
| `form` | URL-encoded form fields as a key/value object, retaining the final value for repeated keys. |
| `form_all` | URL-encoded form fields as arrays, preserving repeated values. |
| `json` | Parsed JSON request body, or `nil` when no JSON body was supplied. |
| `content_type` | Lowercase media type without parameters, or an empty string when absent. |
| `body_size` | Request body size in bytes. |

## Repeated query and form fields

Use `query_all` and `form_all` when a field may be submitted more than once, such as multi-select controls or repeated filters:

```luma
function search(request)
    let tags = request.query_all.tags
    return json({tags: tags})
end

api("/search", "GET", search)
```

The existing `query` and `form` fields keep their previous last-value behavior.

## Case-insensitive headers

HTTP header names are case-insensitive. Use `headers_normalized` when reading a header by a known lowercase name:

```luma
function inspect(request)
    let trace_id = request.headers_normalized["x-request-id"]
    return json({request_id: trace_id})
end

api("/inspect", "GET", inspect)
```

The original `headers` object remains available for compatibility.

## Request cookies

Cookies are available through `request.cookies`:

```luma
function account(request)
    let session_id = request.cookies.session
    return json({has_session: session_id != nil})
end

route("/account", account)
```

Cookie names and values are validated before they are exposed. The parser limits the Cookie header to 8 KiB, accepts at most 100 distinct cookies, and rejects malformed names, control characters, and oversized values. Repeated cookie names use the final value. Cookie values are returned as sent in the Cookie header; percent-encoded sequences are not decoded automatically.

## Input limits and errors

LUMA Web limits request bodies to 1 MiB and parsed query/form fields to 1,000. Oversized bodies receive HTTP 413. Invalid UTF-8, malformed cookie metadata, malformed JSON, and excessive field counts receive HTTP 400. Unsupported non-empty request content types receive HTTP 415. These checks happen before the route handler runs.

JSON request bodies must be objects or arrays. URL-encoded form bodies are decoded as UTF-8. Other request body formats are not currently supported.

## Related references

- [HTTP responses and headers](http-responses.md)
- [LUMA Web overview](overview.md)
- [Browser runtime](browser-runtime.md)

## URL decoding and path limits

LUMA Web accepts origin-form request targets with a maximum length of 16 KiB and a decoded path maximum of 8 KiB. Longer targets receive HTTP 414.

Path and query percent escapes are validated before parsing. Invalid percent escapes, invalid UTF-8 path bytes, control characters, dot segments, encoded slash/backslash separators, and backslash path characters receive HTTP 400. Path separators cannot be smuggled into a single route parameter using percent encoding.

The URL path is decoded once before route matching. Named route parameters are taken from that decoded path without another decoding pass. For example, a parameter sent as %252e%252e is exposed as the literal string %2e%2e, not decoded again into two dots.

Query values and URL-encoded form values are also decoded once, with malformed percent escapes and invalid UTF-8 rejected. Percent-encoded separators remain valid inside query and form values because they do not change route structure.
