# LUMA package format

A package is a source directory with a manifest and an entry module:

~~~text
image-tools/
  luma.toml
  README.md
  LICENSE
  src/main.luma
  examples/
  tests/
  docs/
~~~

Example manifest:

~~~toml
[project]
name = "image-tools"
version = "1.0.0"
description = "Image utilities for LUMA"
entry-point = "src/main.luma"
requires-luma = ">=1.2.0"
authors = ["Developer"]
license = "MIT"
category = "graphics"
keywords = ["images", "pixels"]

[dependencies]
# image-codec = "^2.1.0"
~~~

Names are lowercase and begin with a letter; they may contain digits, hyphens and underscores. Versions use MAJOR.MINOR.PATCH semantic versions (pre-release/build metadata is not currently supported). Category values are defined in the LPM documentation. Package dependencies use the existing range syntax.

Export public functions and values in src/main.luma:

~~~luma
export function hello()
    return "Hello from image-tools"
end
~~~

Installed packages are imported by their package name. Additional modules live below src/.

LPM archives regular files only, rejects symlinks, excludes VCS/virtual-environment/build/cache directories, checks archive size and entry count, rejects traversal/duplicate/special entries, and verifies that the embedded manifest identity, dependency metadata and entry point match registry metadata.
