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

No background updater process or scheduled task is installed; the packaged CLI performs a throttled check when it is launched.


## Terminal update notifications

Packaged LUMA installations quietly check the official GitHub Releases endpoint at most once every 24 hours. If a newer stable version is found, the next LUMA command prints a notice such as:

```text
There is a new LUMA update available: v1.3.0
Run `luma update` to see the update instructions.
```

Run `luma update --check` to check manually or `luma update` to inspect the available release and platform package. The check is skipped for source checkouts and CI environments. Set `LUMA_NO_UPDATE_CHECK=1` to disable background release checks.

**Important:** this release of the updater is notification-only. It does not install updates. A signed release manifest, embedded public-key verification, and a tested Windows-first replacement/rollback flow are still required before `luma update` can safely replace the running installation. Until then, follow the official release page instructions and use the new release's installer; never extract over an existing installation.
