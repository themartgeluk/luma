# LPM security model

- Package names and semantic versions are validated before registry access.
- Registry URLs accept HTTPS and local `file://`; non-local HTTP is rejected.
- Remote publishing requires a bearer token in `LUMA_REGISTRY_TOKEN`; secrets are never read from or written to manifests and are not printed.
- Package archives are limited to 50 MiB compressed and 200 MiB expanded.
- Archive paths must be relative and cannot traverse outside the extraction directory.
- Symlinks, hard links, devices and other special archive entries are rejected.
- Package manifests must match the registry package name and version, and the declared entry point must exist.
- SHA-256 is checked before extraction; cached archives are checked again on every installation.
- Installation extracts files but never imports or executes package code.
- Packages are stored inside the project's `.luma/packages` directory. LUMA's module resolver only searches validated package locations.
- Published versions are immutable in the local registry implementation.

A package's source code still executes when a LUMA program imports it. Review third-party source before adding it as a dependency; archive validation and integrity checks do not prove that code is trustworthy.
