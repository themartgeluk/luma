# Standard library reference

The interpreter exposes modules under the `std.` namespace. They are installed by the interpreter; they are not downloaded separately. Import a module before using it.

```luma
import std.math
import std.strings
say std.math.sqrt(144)
say std.strings.uppercase("luma")
```

All module functions are native host functions exposed to LUMA. They accept positional arguments only. Argument counts are checked by the runtime. Host-library type and value errors can propagate as LUMA runtime errors.

## Module index

| Module | Purpose | Detailed page |
|---|---|---|
| `std.math` | Numeric operations and constants | [Math](stdlib-math.md) |
| `std.strings` | String transformation and search | [Strings](stdlib-strings.md) |
| `std.json` | JSON encode/decode | [JSON](stdlib-json.md) |
| `std.files` | Project-relative file operations | [Files](stdlib-files.md) |
| `std.dates` | Dates, timestamps and formatting | [Dates](stdlib-dates.md) |
| `std.random` | Random values and selection | [Random](stdlib-random.md) |
| `std.system` | Runtime/platform information and environment | [System](stdlib-system.md) |
| `std.collections`, `std.lists` | Functional list helpers | [Collections](stdlib-collections.md) |
| `std.ai` | OpenAI-compatible chat, embeddings and vision | [AI](stdlib-ai.md) |
| `std.data` | CSV tables and data operations | [Data](stdlib-data.md) |
| `std.ml` | Machine-learning models | [Machine learning](stdlib-ml.md) |
| `std.vectors` | SQLite-backed vector storage/search | [Vectors](stdlib-vectors.md) |

## Interpreter-only status

These Python-hosted modules are available to the interpreter. The native standalone compiler does not currently resolve `import` statements or embed these module implementations. A program that imports `std.*` therefore cannot be assumed to compile to a native standalone executable.

## Project-relative file access

File-oriented modules resolve paths under the project root and reject paths that escape it. This is a path boundary, not a general operating-system sandbox: code running in the interpreter may have other capabilities through host integrations or plugins.

## Environment configuration

The AI module optionally reads a project-root `.env` file. Environment variables are also read from the process environment. Do not commit API keys or secrets to source control.
