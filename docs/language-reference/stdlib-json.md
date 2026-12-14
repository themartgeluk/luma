# std.json

Import with `import std.json`.

| Function | Arguments | Description |
|---|---|---|
| `stringify(value)` | 1 | Encode a LUMA-compatible value as compact JSON text |
| `parse(text)` | 1 | Parse JSON text into runtime values |

Encoding uses UTF-8-compatible Unicode text without ASCII escaping and compact separators. Parsing follows the host JSON decoder. Unsupported values (such as functions) cannot be encoded as JSON.

```luma
import std.json
let user = {name: "Ada", active: true, score: 42}
let encoded = std.json.stringify(user)
let decoded = std.json.parse(encoded)
say decoded.name
```

Malformed JSON raises a decoding error. Validate untrusted data and handle parsing failures.
