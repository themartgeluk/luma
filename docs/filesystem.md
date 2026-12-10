# Filesystem

`std.files` offers UTF-8 text file operations: `read(path)`, `write(path, text)`, `append(path, text)`, `exists(path)`, `delete(path)`, `mkdir(path)`, and `list(path)`.

All paths are resolved relative to the directory containing the entry script. Absolute paths and traversal outside that directory are rejected after path resolution. This also prevents symlink escapes. Directories can be created recursively; delete removes files only. Permission, missing-file and encoding errors are reported as runtime errors.

```luma
import std.files
std.files.write("data/notes.txt", "Hello from LUMA!")
say std.files.read("data/notes.txt")
```

This sandbox is a deliberate safety boundary, not a general filesystem API.
