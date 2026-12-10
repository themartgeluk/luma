# LUMA package format

A package is a source directory with a manifest and an entry module:

```text
greeting/
  luma.toml
  README.md
  src/
    main.luma
  examples/
  tests/
```

Example manifest:

```toml
[project]
name = "greeting"
version = "1.0.0"
description = "Greeting helpers"
entry-point = "src/main.luma"
requires-luma = ">=0.4.0"

[dependencies]
# other-package = "^2.0.0"
```

Names are lowercase and begin with a letter; they may contain digits, hyphens and underscores. Versions use MAJOR.MINOR.PATCH semantic versions (pre-release/build metadata is not currently supported). Export the public functions and values in `src/main.luma`:

```luma
export function hello()
    return "Hello from greeting"
end
```

Installed packages are imported by their package name: `import greeting`. Additional public modules can live below `src/`, for example `import greeting.formatting` resolves `src/formatting.luma`. The package entry module is `src/main.luma`.

LPM archives regular files only, rejects symlinks, excludes VCS/virtual-environment/build/cache directories, and verifies that the embedded manifest identity and entry point match registry metadata.
