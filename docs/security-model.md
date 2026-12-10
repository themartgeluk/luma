# LUMA security model

**Status: experimental language and toolchain.** LUMA does not currently provide a sandbox for running untrusted programs. Running a LUMA program gives it the operating-system permissions of the current user.

## Existing protections

- Project file helpers resolve requested paths and reject paths outside the project root.
- Project and package module resolution resolves paths and verifies that the final file remains inside its allowed root.
- LUMA Web and LUMA Server static-file handlers confine resolved files to the public directory.
- Web and server database paths are checked against the project root; database values use SQLite parameters rather than SQL string interpolation.
- LUMA Web validates CSRF tokens for state-changing requests and uses SameSite=Strict and HttpOnly cookies. The Secure cookie attribute is enabled with `LUMA_SECURE_COOKIES=1`.
- LUMA Web escapes rendered text and attributes and rejects event-handler attributes in its element builder.
- LPM verifies package archive SHA-256 metadata, limits compressed and expanded package sizes, rejects absolute/traversal paths and symbolic/hard links, and extracts regular files itself. It also caps archive entries at 10,000 and rejects duplicate paths.
- LPM installs package source files only. It does not run arbitrary package installation scripts.
- Native compilation invokes the selected C compiler using an argument array rather than a shell command string. This does not make the compiler or resulting executable a sandbox.

## Important limitations

- The interpreter is not a security boundary. LUMA programs and imported modules execute in-process with the permissions of the user running LUMA.
- Package hashes provide integrity relative to registry metadata, not publisher identity. Package signing, provenance, dependency allow-lists and a trusted transparency log are not implemented.
- Registry transport relies on HTTPS and the host platform's certificate validation. A malicious or compromised registry can still publish malicious source with matching metadata.
- LUMA Server does not currently provide a built-in authentication system, authorization policy, rate limiting, or general CSRF protection. Deploy it behind a correctly configured TLS-terminating reverse proxy and implement application-level authentication and authorization.
- LUMA Web's built-in development server is intended for local development, not direct exposure to the public internet.
- Secrets should be supplied through environment variables or an external secret manager. Do not commit .env files, API keys, tokens, or credentials.
- No general resource quota, memory isolation, syscall filter, or process sandbox is provided. A loop guard does not prevent every form of CPU or memory exhaustion.
- Filesystem path checks reduce traversal risk but do not constitute protection against a hostile concurrent process changing symlinks between validation and use (TOCTOU).

## Safe deployment guidance

1. Run LUMA applications as a dedicated, unprivileged OS account.
2. Keep project files, package caches and writable data separate from system directories.
3. Do not run code from untrusted repositories or packages on a machine containing valuable credentials.
4. Keep the LUMA runtime, Python, C toolchain and operating system patched.
5. Put network services behind TLS, request-size limits, timeouts, rate limits and an authentication layer.
6. Keep secrets out of source control and logs; rotate any credential that may have been exposed.
7. Review package source before installing it, even though LPM does not execute install scripts.

## Reporting vulnerabilities

Report security issues privately to the repository maintainers rather than publishing an exploit against users. Include the affected version, platform, impact and a minimal safe reproduction. Do not include real credentials or private user data.
