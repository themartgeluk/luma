# std.system

Import with `import std.system`.

| Member | Kind | Description |
|---|---|---|
| `cwd()` | function | Project root path used by the LUMA runtime |
| `env(key, default)` | function | Read an environment variable, optionally returning a default |
| `os` | value | Operating-system name from the host platform module |
| `platform` | value | Host platform description string |
| `version` | value | LUMA package version |
| `args` | value | Snapshot list of process command-line arguments after the executable |

`env` accepts one or two arguments. Missing variables return nil unless a default is supplied. Environment values are strings.

```luma
import std.system
say std.system.version
say std.system.os
let mode = std.system.env("APP_MODE", "development")
say mode
```

Environment variables may contain secrets. Avoid printing them to logs or exposing them in application responses.
