# Updating LUMA

## Terminal update notifications

Official packaged LUMA installations check the official GitHub Releases endpoint at most once every 24 hours. If a newer stable version is available, the next CLI launch prints a notice:

```text
LUMA 1.2.0
There is a new LUMA update available: v1.3.0
Run `luma update` to install it.
```

The check is skipped for source checkouts and CI. Set `LUMA_NO_UPDATE_CHECK=1` to disable launch-time checks. The check only displays a notice; it never downloads or installs in the background.

## Windows self-update

On Windows x64, run:

- `luma update --check` — verify the latest signed release and confirm that a compatible update package exists. It does not download the package or change installed files.
- `luma update` — download and verify the official update, run the staged package health check, ask for confirmation, then hand off activation to a detached helper after the running CLI exits.
- `luma update --version v1.3.0` — request a specific stable release.

The updater verifies the Ed25519 signature on `luma-release.json`, confirms the release tag, checks the signed archive size and SHA-256 digest, rejects unsafe ZIP paths and symbolic links, validates every managed package file against `luma-install.json`, and runs `luma.exe setup --check` before offering activation.

Activation uses the same Windows installer staging and rollback path as a normal upgrade. The previous installation is retained as a backup. Existing PATH and .luma association ownership state is preserved; the updater does not silently opt the user into new PATH or file-association changes. For Inno Setup installations, the existing uninstaller registration files are carried forward.

If verification fails, the update is cancelled before the installed directory is changed. If activation fails, the installer attempts to restore the previous installation. Do not manually extract an update archive over an existing installation.

## macOS and Linux

On macOS Apple Silicon, `luma update` uses the signed ARM64 archive and the existing staged shell installer. It waits for the running LUMA process to exit, preserves the existing install and executable-link directories, then activates the verified package with the installer's rollback behavior. Linux x64 currently supports signed `luma update --check` only; in-place Linux activation remains a later milestone.

## Release signing configuration (maintainers)

Release signing is deliberately fail-closed. A tag release will not publish if the signing secret and matching public-key repository variable are missing or inconsistent.

Generate a dedicated Ed25519 key pair on a trusted maintainer machine:

```sh
openssl genpkey -algorithm ED25519 -out luma-release-private.pem
openssl pkey -in luma-release-private.pem -pubout -out luma-release-public.pem
openssl pkey -pubin -in luma-release-public.pem -outform DER | tail -c 32 | base64
```

Configure the repository:

1. Add the complete contents of `luma-release-private.pem` as the Actions repository secret `LUMA_RELEASE_SIGNING_KEY`.
2. Add the base64 output from the last command as the repository Actions variable `LUMA_RELEASE_PUBLIC_KEY`.
3. Keep the private key offline and backed up securely. Never commit it, put it in a workflow artifact, or add it to a release.
4. Ensure the public-key variable is set before building a release tag. The key is embedded in the portable packages; the private key is used only by the release-signing job.

The release workflow verifies that the public key derived from the private signing key exactly matches the configured public-key variable. It signs the canonical release-manifest bytes with OpenSSL Ed25519 after every platform package and checksum has been verified. The detached signature is published as `luma-release.json.sig`.

If the signing key is lost or compromised, stop publishing updates with it. Key rotation requires shipping a new trusted public key in a separately authenticated LUMA release before changing the signing key used for subsequent releases.

## Existing manual installer route

The Windows installer and the macOS/Linux shell installers continue to support staged upgrades. They verify the package's managed-file hashes, run a health check, activate the staged directory and attempt rollback if activation fails. The signed updater adds publisher-authenticated release metadata before it delegates to these existing installation safeguards.
