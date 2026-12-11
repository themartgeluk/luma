# Updating LUMA

The installer supports a staged in-place upgrade from an existing LUMA-managed portable installation:

1. It refuses to overwrite an unrelated directory.
2. It extracts/copies the new package into a sibling staging directory.
3. It verifies managed-file SHA-256 checksums and runs luma setup --check.
4. It moves the previous LUMA directory to a uniquely named temporary backup. The backup is retained after a successful upgrade so files users may have placed inside the old application directory are not silently discarded.
5. It activates the staged directory and verifies luma version.
6. If activation fails, it restores the previous directory. After a successful upgrade, remove the printed backup directory manually only after confirming that it contains no user data you need.

Do not extract a new release over the old installation manually. Use its install.ps1 or install.sh.

## Checking for a release

Run luma setup --update. This checks the official GitHub Releases endpoint and reports the latest published tag. It does not download or execute an update.

Automatic updating is deliberately disabled. Releases do not yet provide signed update metadata or a complete signature-verification and rollback protocol. SHA-256 checksums detect accidental corruption but do not independently authenticate a publisher. Download packages only from the official LUMA repository and verify checksums published with that release.

No background updater is installed.
