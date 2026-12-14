# Downloads page

The Downloads page is a static HTML page whose release information is filled in by `website/app.js`. It does not contain hard-coded download versions.

## How release lookup works

1. The browser requests the GitHub API endpoint `GET https://api.github.com/repos/themartgeluk/luma/releases/latest`.
2. The page reads the release tag/name, release notes URL and published assets.
3. For each supported row, the script searches the asset names using a platform-specific filename pattern.
4. When a matching asset exists, its official GitHub `browser_download_url` becomes the download link.
5. If an asset with the same filename plus `.sha256` exists, the page displays a checksum link.
6. If no asset exists for a platform, the page says that the package is not included in the release.
7. If GitHub cannot be reached or there is no stable release, the page falls back to the GitHub Releases page and displays a status message.

The website does not mirror installer files. Downloads are delivered by GitHub Releases.

## Asset matching

The current frontend looks for these filename patterns:

| Platform | Required asset pattern |
|---|---|
| Windows | `Windows-X64-setup.exe` |
| macOS | `macOS-ARM64.pkg` |
| Linux | `Linux-X64.tar.gz` |

These are filename patterns, not a promise that every platform has a current package. A platform is shown as available only when the latest release actually contains a matching asset.

## Checksums

A checksum link appears only when the release includes an asset named exactly `<package-filename>.sha256`. The page does not calculate the checksum in the browser; it links to the published checksum file. Users should compare the published SHA-256 value with a locally calculated value using a trusted local utility.

## Updating the download list

To publish a new release, publish the correct package assets and optional checksum sidecars on the GitHub Release. The website updates automatically on its next page load; no HTML edit is required for a normal version update.

If an asset is missing or named differently, the corresponding platform row remains unavailable. Check the release asset list and filename before changing the matching rules in `website/app.js`.
