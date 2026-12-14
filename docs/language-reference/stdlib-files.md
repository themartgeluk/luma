# std.files

Import with `import std.files`. Paths are resolved relative to the project root discovered for the current program. Absolute paths and paths that resolve outside the project root are rejected.

| Function | Arguments | Description |
|---|---|---|
| `read(path)` | 1 | Read a UTF-8 text file; file must exist |
| `write(path, data)` | 2 | Create/replace a UTF-8 text file; parent directories are created |
| `append(path, data)` | 2 | Append text to a UTF-8 file; parent directories are created |
| `exists(path)` | 1 | Test whether the path exists |
| `delete(path)` | 1 | Delete an existing file (not a directory) |
| `mkdir(path)` | 1 | Create a directory and missing parents |
| `list(path)` | 1 | Return sorted names of directory entries |

`write` and `append` convert data to text. These APIs are for text files; they do not expose binary file handles.

```luma
import std.files
std.files.mkdir("data")
std.files.write("data/notes.txt", "First line\n")
std.files.append("data/notes.txt", "Second line\n")
say std.files.read("data/notes.txt")
say std.files.list("data")
```

The path check prevents straightforward traversal outside the project root. It is not a complete sandbox against hostile filesystem races or other host capabilities.
