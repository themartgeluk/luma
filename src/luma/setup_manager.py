"""Installation diagnostics and safe maintenance for LUMA distributions.

The setup manager verifies signed releases before delegating Windows activation to the
existing staged installer and rollback path.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import posixpath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tarfile
import shlex
import time
import urllib.error
import urllib.request
import urllib.parse
import zipfile
from pathlib import Path, PurePosixPath

from . import __version__

REPOSITORY = "themartgeluk/luma"
MANIFEST_NAME = "luma-install.json"
RUNTIME_FILES = (
    "luma_runtime.c", "luma_runtime.h", "luma_vm.c", "luma_vm.h",
    "luma_stdlib.c", "luma_stdlib.h",
)


def installation_root() -> Path:
    """Return the root of a frozen distribution or the active source checkout."""
    if getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def user_config_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA")
        return Path(base) / "LUMA" if base else Path.home() / "AppData" / "Roaming" / "LUMA"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "LUMA"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "luma"


def _safe_relative(value: str) -> Path:
    path = PurePosixPath(value)
    if not value or path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"unsafe installation manifest path: {value!r}")
    if "\\" in value or (path.parts and ":" in path.parts[0]):
        raise ValueError(f"unsafe installation manifest path: {value!r}")
    return Path(*path.parts)


def _inside(root: Path, relative: str) -> Path:
    safe = _safe_relative(relative)
    candidate = root / safe
    root_resolved = root.resolve()
    if not candidate.resolve(strict=False).is_relative_to(root_resolved):
        raise ValueError(f"installation path escapes its root: {relative!r}")
    current = root
    for part in safe.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"refusing to follow symlink in managed path: {relative!r}")
    return candidate


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _manifest(root: Path) -> dict | None:
    path = _inside(root, MANIFEST_NAME)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != 1 or data.get("product") != "LUMA":
        raise ValueError("unsupported or invalid LUMA installation manifest")
    executable = data.get("executable")
    if executable is not None:
        if not isinstance(executable, dict) or not isinstance(executable.get("path"), str):
            raise ValueError("installation manifest executable entry is invalid")
        if not re.fullmatch(r"[0-9a-f]{64}", str(executable.get("sha256", ""))):
            raise ValueError("installation manifest executable digest is invalid")
        _safe_relative(executable["path"])
    if not isinstance(data.get("files"), list):
        raise ValueError("installation manifest has no file list")
    for item in data["files"]:
        if not isinstance(item, dict):
            raise ValueError("installation manifest file entries must be objects")
        if not isinstance(item.get("path"), str) or not isinstance(item.get("sha256"), str):
            raise ValueError("installation manifest file entries require path and sha256 strings")
        if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]):
            raise ValueError("installation manifest contains an invalid SHA-256 digest")
        if "recovery" in item and not isinstance(item["recovery"], str):
            raise ValueError("installation recovery paths must be strings")
        _safe_relative(item["path"])
        if item.get("recovery"):
            _safe_relative(item["recovery"])
    return data


def _runtime_directory(root: Path) -> Path | None:
    candidates = [root / "share" / "luma" / "native" / "runtime"]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.insert(0, Path(meipass) / "share" / "luma" / "native" / "runtime")
    try:
        from .compiler import native_runtime_dir
        candidates.append(native_runtime_dir())
    except Exception:
        pass
    for candidate in candidates:
        if all((candidate / name).is_file() for name in RUNTIME_FILES):
            return candidate
    return None


def inspect_installation() -> tuple[list[str], list[str], Path]:
    root = installation_root()
    good: list[str] = []
    problems: list[str] = []
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve()
        good.append(f"Executable: {executable}")
    else:
        executable = Path(sys.executable).resolve()
        good.append(f"Python-hosted installation: {executable}")
    good.append(f"Installation root: {root}")
    good.append(f"Version: {__version__}")
    good.append(f"Platform: {platform.system()} {platform.machine()}")

    runtime = _runtime_directory(root)
    if runtime:
        good.append(f"Native runtime sources: {runtime}")
    else:
        problems.append("Native runtime source bundle is missing or incomplete.")

    manifest = None
    try:
        manifest = _manifest(root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        problems.append(f"Installation manifest is invalid: {exc}")
    if manifest is not None:
        if manifest.get("build_commit"):
            good.append(f"Build commit: {manifest['build_commit']}")
        executable_entry = manifest.get("executable")
        if executable_entry:
            try:
                executable_path = _inside(root, executable_entry["path"])
                if not executable_path.is_file():
                    problems.append(f"Missing executable: {executable_entry['path']}")
                elif _digest(executable_path) != executable_entry["sha256"]:
                    problems.append(f"Executable checksum mismatch: {executable_entry['path']}")
            except (KeyError, TypeError, ValueError, OSError) as exc:
                problems.append(f"Invalid executable manifest entry: {exc}")
        for item in manifest["files"]:
            try:
                relative = item["path"]
                expected = item["sha256"]
                target = _inside(root, relative)
                if not target.is_file():
                    problems.append(f"Missing managed file: {relative}")
                elif _digest(target) != expected:
                    problems.append(f"Checksum mismatch: {relative}")
            except (KeyError, TypeError, ValueError, OSError) as exc:
                problems.append(f"Invalid managed-file entry: {exc}")
        if not problems:
            good.append(f"Managed files verified: {len(manifest['files'])}")
    else:
        good.append("No portable-distribution manifest (source/editable installation).")

    if shutil.which("clang") or shutil.which("gcc") or shutil.which("cc"):
        good.append("C compiler: available (native build can be attempted).")
    else:
        good.append("C compiler: not installed (optional; required only for luma build).")
    config = user_config_dir()
    good.append(f"User configuration: {config} ({'present' if config.is_dir() else 'not created'})")
    return good, problems, root


def version_string() -> str:
    detail = f"{sys.platform}/{platform.machine()}"
    try:
        manifest = _manifest(installation_root())
        if manifest and manifest.get("build_commit"):
            detail += f"; build {str(manifest['build_commit'])[:12]}"
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    return f"LUMA {__version__} ({detail})"


def check() -> int:
    good, problems, _ = inspect_installation()
    for item in good:
        print(f"[OK] {item}")
    for item in problems:
        print(f"[WARN] {item}", file=sys.stderr)
    print("Installation check: " + ("needs attention" if problems else "passed"))
    return 1 if problems else 0


def repair() -> int:
    root = installation_root()
    try:
        manifest = _manifest(root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Cannot repair: installation manifest is unavailable or invalid: {exc}", file=sys.stderr)
        return 1
    if manifest is None:
        print("This is not a managed portable installation. Reinstall it using the original package.", file=sys.stderr)
        return 1
    repaired = 0
    failures = []
    for item in manifest["files"]:
        try:
            relative = item["path"]
            expected = item["sha256"]
            recovery_relative = item.get("recovery")
            target = _inside(root, relative)
            if target.is_file() and _digest(target) == expected:
                continue
            if not recovery_relative:
                raise ValueError("no bundled recovery copy")
            source = _inside(root, recovery_relative)
            if not source.is_file() or _digest(source) != expected:
                raise ValueError("bundled recovery copy is missing or failed its checksum")
            target.parent.mkdir(parents=True, exist_ok=True)
            # Create an unpredictable, exclusive temporary file beside the
            # target. Never delete or overwrite a user-created predictable
            # "*.luma-repair-tmp" file during repair.
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{target.name}.luma-repair-",
                suffix=".tmp",
                dir=target.parent,
            )
            os.close(descriptor)
            temporary = Path(temporary_name)
            try:
                shutil.copyfile(source, temporary)
                # Preserve executable bits and other file metadata when a
                # repaired launcher or executable replaces the damaged file.
                shutil.copystat(source, temporary)
                if _digest(temporary) != expected:
                    raise ValueError("repaired copy failed checksum verification")
                os.replace(temporary, target)
                repaired += 1
            finally:
                temporary.unlink(missing_ok=True)
        except (KeyError, TypeError, ValueError, OSError) as exc:
            failures.append(f"{item.get('path', '<unknown>')}: {exc}")
    print(f"Repaired managed files: {repaired}")
    for failure in failures:
        print(f"[ERROR] {failure}", file=sys.stderr)
    return 1 if failures else check()


def _version_tuple(value: str) -> tuple[int, int, int] | None:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:\+[0-9A-Za-z.-]+)?", value)
    return tuple(int(part) for part in match.groups()) if match else None


def _release_asset_name() -> str | None:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "windows" and machine in ("amd64", "x86_64"):
        return "Windows-X64-setup.exe"
    if system == "darwin" and machine in ("arm64", "aarch64"):
        return "macOS-ARM64.tar.gz"
    if system == "linux" and machine in ("x86_64", "amd64"):
        return "Linux-X64.tar.gz"
    return None


def latest_release(timeout: float = 8) -> tuple[str | None, list[str], str | None]:
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "LUMA-Setup"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("GitHub release response was not an object")
        tag = data.get("tag_name")
        assets = data.get("assets", [])
        if not isinstance(tag, str) or not isinstance(assets, list):
            raise ValueError("GitHub release metadata is incomplete")
        names = [item["name"] for item in assets if isinstance(item, dict) and isinstance(item.get("name"), str)]
        return tag, names, None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        return None, [], str(exc)


def update_check() -> int:
    tag, assets, error = latest_release()
    if error:
        print(f"Could not check GitHub Releases: {error}", file=sys.stderr)
        return 1
    if not tag:
        print("No published stable LUMA release is available.")
        return 0
    installed = _version_tuple(__version__)
    available = _version_tuple(tag)
    print(f"Installed version: {__version__}")
    print(f"Latest published release: {tag}")
    if installed is None or available is None:
        print("Version compatibility could not be determined from the release tag.")
    elif available > installed:
        print("A newer LUMA version is available.")
    elif available == installed:
        print("This installation is up to date.")
    else:
        print("This installation is newer than the latest published release.")
    expected = _release_asset_name()
    if expected is None:
        print(f"No Phase 24 package target is configured for {platform.system()} {platform.machine()}.")
    else:
        compatible_packages = [
            name for name in assets
            if name.endswith(expected) and not name.endswith(".sha256")
        ]
        if not compatible_packages:
            print(f"The latest release does not contain a compatible package ({expected}).")
        else:
            package_name = compatible_packages[0]
            if package_name + ".sha256" not in assets:
                print(f"Compatible package found, but its SHA-256 sidecar is missing: {package_name}")
            else:
                print(f"Compatible package and SHA-256 sidecar found: {package_name}")
    print("This legacy setup check does not authenticate release signatures.")
    print("Use luma update --check to verify signed release metadata or luma update to install a verified update.")
    return 0



MAX_UPDATE_PACKAGE_BYTES = 2 * 1024 * 1024 * 1024
RELEASE_MANIFEST_NAME = "luma-release.json"
RELEASE_SIGNATURE_NAME = "luma-release.json.sig"


def _release_details(tag: str | None = None) -> tuple[dict | None, str | None]:
    endpoint = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
    if tag:
        safe_tag = urllib.parse.quote(tag, safe="")
        endpoint = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{safe_tag}"
    request = urllib.request.Request(
        endpoint,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "LUMA-Updater"},
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
            raise ValueError("GitHub release metadata is incomplete")
        assets = {}
        for item in data["assets"]:
            if not isinstance(item, dict):
                continue
            name, url = item.get("name"), item.get("browser_download_url")
            if isinstance(name, str) and isinstance(url, str) and url.startswith("https://github.com/"):
                assets[name] = {"url": url, "size": item.get("size")}
        return {"tag": data.get("tag_name"), "assets": assets}, None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        return None, str(exc)


class _GitHubAssetRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        parsed = urllib.parse.urlparse(new_url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not (
            host == "github.com" or host.endswith(".githubusercontent.com")
        ):
            raise ValueError("release asset redirected outside the trusted HTTPS GitHub hosts")
        return super().redirect_request(request, response, code, message, headers, new_url)


def _download_release_asset(url: str, destination: Path, maximum: int = MAX_UPDATE_PACKAGE_BYTES) -> None:
    if not url.startswith("https://github.com/"):
        raise ValueError("release asset URL is not on the official GitHub host")
    request = urllib.request.Request(url, headers={"User-Agent": "LUMA-Updater"})
    total = 0
    opener = urllib.request.build_opener(_GitHubAssetRedirectHandler())
    with opener.open(request, timeout=60) as response, destination.open("wb") as output:
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > maximum:
            raise ValueError("release asset exceeds the maximum permitted download size")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > maximum:
                raise ValueError("release asset exceeds the maximum permitted download size")
            output.write(chunk)


def _verify_release_manifest(raw: bytes, signature_text: str, public_key: bytes) -> dict:
    from .update_security import verify_ed25519

    try:
        signature = base64.b64decode(signature_text.strip(), validate=True)
        manifest = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("release manifest or signature encoding is invalid") from exc
    if not verify_ed25519(public_key, raw, signature):
        raise ValueError("release manifest signature verification failed")
    if not isinstance(manifest, dict) or manifest.get("schema") != 1 or manifest.get("product") != "LUMA":
        raise ValueError("signed release manifest has an unsupported schema or product")
    if not isinstance(manifest.get("tag"), str) or not isinstance(manifest.get("assets"), list):
        raise ValueError("signed release manifest is incomplete")
    seen = set()
    for asset in manifest["assets"]:
        if not isinstance(asset, dict):
            raise ValueError("signed release asset entry is invalid")
        name, digest, size = asset.get("name"), asset.get("sha256"), asset.get("size")
        if not isinstance(name, str) or name in seen or not re.fullmatch(r"[0-9a-f]{64}", str(digest)):
            raise ValueError("signed release asset name or digest is invalid")
        if not isinstance(size, int) or size < 0:
            raise ValueError("signed release asset size is invalid")
        seen.add(name)
    return manifest


def _verify_package_tree(package_root: Path, expected_version: str) -> None:
    manifest = _manifest(package_root)
    if manifest is None or manifest.get("version") != expected_version:
        raise ValueError("downloaded package version does not match the signed release tag")
    if manifest.get("platform") != platform.system().lower():
        raise ValueError("downloaded package targets a different operating system")
    if manifest.get("architecture") != platform.machine().lower():
        raise ValueError("downloaded package targets a different CPU architecture")
    for item in manifest["files"]:
        target = _inside(package_root, item["path"])
        if not target.is_file() or _digest(target) != item["sha256"]:
            raise ValueError(f"downloaded package failed managed-file verification: {item['path']}")
    executable = manifest.get("executable")
    if not executable:
        raise ValueError("downloaded package has no executable integrity record")
    executable_path = _inside(package_root, executable["path"])
    if not executable_path.is_file() or _digest(executable_path) != executable["sha256"]:
        raise ValueError("downloaded LUMA executable failed integrity verification")


def _extract_verified_windows_archive(archive: Path, destination: Path) -> Path:
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.infolist()
        if not members or len(members) > 50000:
            raise ValueError("update archive has an invalid number of entries")
        if sum(member.file_size for member in members) > MAX_UPDATE_PACKAGE_BYTES:
            raise ValueError("update archive expands beyond the maximum permitted size")
        seen = set()
        for member in members:
            relative = member.filename.replace("\\", "/")
            parts = PurePosixPath(relative).parts
            if relative.startswith("/") or re.match(r"^[A-Za-z]:", relative) or ":" in relative:
                raise ValueError("update archive contains an absolute or alternate-stream path")
            if any(part in ("", ".", "..") or part.endswith((" ", ".")) for part in parts):
                raise ValueError("update archive contains a path traversal or unsafe path")
            if not (relative == "luma" or relative.startswith("luma/")):
                raise ValueError("update archive contains files outside the luma/ directory")
            if relative in seen:
                raise ValueError("update archive contains duplicate paths")
            seen.add(relative)
            mode = (member.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise ValueError("update archive contains a symbolic link")
        bundle.extractall(destination)
    package_root = destination / "luma"
    if not package_root.is_dir():
        raise ValueError("Windows update archive does not contain the expected luma/ directory")
    return package_root


def _schedule_windows_activation(package_root: Path, install_root: Path, workspace: Path) -> None:
    installer = package_root / "install.ps1"
    if not installer.is_file():
        raise ValueError("verified update package is missing install.ps1")
    quote = lambda value: "'" + str(value).replace("'", "''") + "'"
    script = (
        "$ErrorActionPreference = 'Stop'\n"
        f"$parentPid = {os.getpid()}\n"
        f"$installer = {quote(installer)}\n"
        f"$installRoot = {quote(install_root)}\n"
        f"$workspace = {quote(workspace)}\n"
        "Start-Transcript -Path (Join-Path $workspace 'activation.log') -Force | Out-Null\n"
        "while (Get-Process -Id $parentPid -ErrorAction SilentlyContinue) { Start-Sleep -Milliseconds 300 }\n"
        "& $installer -InstallDir $installRoot -Yes -NoPrompt -FromInnoSetup\n"
        "if (-not $?) { throw 'LUMA staged installer failed; its rollback handler should have restored the previous installation.' }\n"
        "Stop-Transcript | Out-Null\n"
        "Start-Sleep -Seconds 2\n"
        "Remove-Item -LiteralPath $workspace -Recurse -Force -ErrorAction SilentlyContinue\n"
    )
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        close_fds=True, creationflags=flags,
    )




def _extract_verified_macos_archive(archive: Path, destination: Path) -> Path:
    with tarfile.open(archive, "r:gz") as bundle:
        members = bundle.getmembers()
        if not members or len(members) > 50000:
            raise ValueError("update archive has an invalid number of entries")
        if sum(member.size for member in members if member.isfile()) > MAX_UPDATE_PACKAGE_BYTES:
            raise ValueError("update archive expands beyond the maximum permitted size")
        seen = set()
        symlinks = []
        regular_files = []
        directories = []
        for member in members:
            relative = member.name
            if "\\" in relative:
                raise ValueError("update archive contains a non-portable path")
            parts = PurePosixPath(relative).parts
            if relative.startswith("/") or ":" in relative or any(
                part in ("", ".", "..") or part.endswith((" ", ".")) for part in parts
            ):
                raise ValueError("update archive contains an unsafe path")
            if not (relative == "luma" or relative.startswith("luma/")):
                raise ValueError("update archive contains files outside the luma/ directory")
            if relative in seen:
                raise ValueError("update archive contains duplicate paths")
            seen.add(relative)
            if member.isdir():
                directories.append((member, parts))
            elif member.isfile():
                regular_files.append((member, parts))
            elif member.issym():
                link_target = member.linkname
                if not link_target or link_target.startswith("/") or "\\" in link_target:
                    raise ValueError("update archive contains an unsafe symbolic link")
                resolved_target = posixpath.normpath(posixpath.join(posixpath.dirname(relative), link_target))
                if resolved_target == relative or not (
                    resolved_target == "luma" or resolved_target.startswith("luma/")
                ):
                    raise ValueError("update archive symbolic link escapes the package directory")
                symlinks.append((member, parts))
            else:
                raise ValueError("update archive contains a hard link or special file")

        destination.mkdir(parents=True, exist_ok=True)
        for member, parts in directories:
            target = destination.joinpath(*parts)
            target.mkdir(parents=True, exist_ok=True)
        for member, parts in regular_files:
            target = destination.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            current = destination
            for part in parts[:-1]:
                current = current / part
                if current.is_symlink():
                    raise ValueError("update archive would write through a symbolic link")
            source = bundle.extractfile(member)
            if source is None:
                raise ValueError("update archive contains an unreadable file")
            with source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            os.chmod(target, member.mode & 0o777)
        # Create links only after all regular files have been written, so an
        # archive cannot redirect a later extraction write through a link.
        for member, parts in symlinks:
            target = destination.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            current = destination
            for part in parts[:-1]:
                current = current / part
                if current.is_symlink():
                    raise ValueError("update archive would create a link through another symbolic link")
            os.symlink(member.linkname, target)
    package_root = destination / "luma"
    if not package_root.is_dir():
        raise ValueError("macOS update archive does not contain the expected luma/ directory")
    return package_root


def _schedule_macos_activation(package_root: Path, install_root: Path, workspace: Path) -> None:
    installer = package_root / "install.sh"
    if not installer.is_file():
        raise ValueError("verified update package is missing install.sh")
    bin_record = install_root / "share" / "luma" / "bin-directory.txt"
    if not bin_record.is_file():
        raise ValueError("the existing installation has no executable-link ownership record; use the manual installer")
    bin_directory = bin_record.read_text(encoding="utf-8").strip()
    if not bin_directory or not Path(bin_directory).is_absolute():
        raise ValueError("the existing executable-link directory record is invalid")
    bin_path = Path(bin_directory)
    if not bin_path.is_dir():
        raise ValueError("the existing executable-link directory is missing")
    for link_name in ("luma", "lpm"):
        link = bin_path / link_name
        expected_target = install_root / link_name
        if not link.is_symlink() or link.resolve(strict=False) != expected_target.resolve(strict=False):
            raise ValueError("existing LUMA executable links are not owned by this installation; use the manual installer")
    helper = workspace / "activate-update.sh"
    helper.write_text(
        "#!/bin/sh\nset -eu\n"
        f"parent_pid={os.getpid()}\n"
        f"workspace={shlex.quote(str(workspace))}\n"
        "exec >> \"$workspace/activation.log\" 2>&1\n"
        "while kill -0 \"$parent_pid\" 2>/dev/null; do sleep 0.3; done\n"
        f"export LUMA_INSTALL_DIR={shlex.quote(str(install_root))}\n"
        f"export LUMA_BIN_DIR={shlex.quote(bin_directory)}\n"
        f"sh {shlex.quote(str(installer))} --yes\n"
        f"rm -rf -- {shlex.quote(str(workspace))}\n",
        encoding="utf-8",
    )
    helper.chmod(0o700)
    subprocess.Popen(
        ["/bin/sh", str(helper)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        close_fds=True, start_new_session=True,
    )


def update_command(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="luma update", description="Verify and install an official LUMA release.")
    parser.add_argument("--check", action="store_true", help="verify the latest release without installing it")
    parser.add_argument("--version", help="install a specific stable release tag, for example v1.3.0")
    args = parser.parse_args(argv)
    if args.version and not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("--version must be a stable version tag such as v1.3.0")

    if not (getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None)):
        print("Self-updating is available only in an official managed portable installation.", file=sys.stderr)
        return 1
    workspace: Path | None = None
    keep_workspace = False
    try:
        root = installation_root()
        install_manifest = _manifest(root)
        if install_manifest is None:
            raise ValueError("this installation is not managed by the official LUMA installer")
        key_path = _inside(root, "share/luma/update-public-key.bin")
        if not key_path.is_file():
            migration_hint = (
                "download and run the latest official Windows installer once"
                if os.name == "nt" else
                "download and install the latest official macOS package once"
                if sys.platform == "darwin" else
                "install the latest official LUMA package manually once"
            )
            raise ValueError(f"this installation predates signed updates; {migration_hint} to enable verified self-updates")
        key_entry = next(
            (item for item in install_manifest["files"] if item.get("path") == "share/luma/update-public-key.bin"),
            None,
        )
        if key_entry is None or _digest(key_path) != key_entry["sha256"]:
            raise ValueError("embedded release verification key failed its installation integrity check")
        public_key = key_path.read_bytes()
        if len(public_key) != 32:
            raise ValueError("embedded release verification key is invalid")

        print("Checking for official LUMA updates...")
        release, error = _release_details(args.version)
        if error or release is None:
            raise ValueError(f"could not retrieve official release metadata: {error}")
        tag = release["tag"]
        if not isinstance(tag, str) or (args.version and tag != args.version):
            raise ValueError("GitHub returned an unexpected release tag")
        current, available = _version_tuple(__version__), _version_tuple(tag)
        if current is None or available is None:
            raise ValueError("installed or release version is not a stable semantic version")

        assets = release["assets"]
        manifest_asset, signature_asset = assets.get(RELEASE_MANIFEST_NAME), assets.get(RELEASE_SIGNATURE_NAME)
        if not manifest_asset or not signature_asset:
            raise ValueError("release is missing its signed update manifest or signature")
        workspace = Path(tempfile.mkdtemp(prefix="luma-update-"))
        manifest_path, signature_path = workspace / RELEASE_MANIFEST_NAME, workspace / RELEASE_SIGNATURE_NAME
        _download_release_asset(manifest_asset["url"], manifest_path, 1024 * 1024)
        _download_release_asset(signature_asset["url"], signature_path, 4096)
        print("Verifying signed release metadata...")
        signed = _verify_release_manifest(
            manifest_path.read_bytes(), signature_path.read_text(encoding="ascii"), public_key
        )
        if signed["tag"] != tag:
            raise ValueError("signed manifest tag does not match the selected release")
        # Authenticate release metadata even when this installation is already
        # current; --check must never report an unverified "up to date" result.
        if available <= current:
            print(f"LUMA {__version__} is already up to date (latest: {tag}).")
            return 0

        if args.check:
            platform_suffix = (
                "Windows-X64.zip" if os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64") else
                "macOS-ARM64.tar.gz" if sys.platform == "darwin" and platform.machine().lower() in ("arm64", "aarch64") else
                "Linux-X64.tar.gz" if sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64") else
                None
            )
            if platform_suffix is None or not any(
                item["name"].endswith(platform_suffix) and item["name"] in assets
                for item in signed["assets"]
            ):
                raise ValueError("the signed release has no package for this platform")
            print(f"Verified update available: LUMA {tag}. No update package was downloaded or installed.")
            if os.name != "nt":
                print("In-place installation is not enabled for this platform yet.")
            return 0
        windows_update = os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64")
        macos_update = sys.platform == "darwin" and platform.machine().lower() in ("arm64", "aarch64")
        if not (windows_update or macos_update):
            raise ValueError("verified in-place installation is currently supported on Windows x64 and macOS Apple Silicon")
        package_name = (
            f"luma-{tag[1:]}-Windows-X64.zip" if windows_update
            else f"luma-{tag[1:]}-macOS-ARM64.tar.gz"
        )
        package_record = next((item for item in signed["assets"] if item["name"] == package_name), None)
        package_api_asset = assets.get(package_name)
        if not package_record or not package_api_asset:
            raise ValueError(f"signed release does not contain the compatible update package {package_name}")
        if package_api_asset.get("size") not in (None, package_record["size"]):
            raise ValueError("GitHub asset size differs from the signed manifest")

        archive = workspace / package_name
        print(f"Downloading and verifying LUMA {tag}...")
        _download_release_asset(package_api_asset["url"], archive)
        print("Verifying downloaded package integrity...")
        if archive.stat().st_size != package_record["size"] or _digest(archive) != package_record["sha256"]:
            raise ValueError("downloaded update package failed signed size or SHA-256 verification")
        extraction = workspace / "extracted"
        extraction.mkdir()
        package_root = (
            _extract_verified_windows_archive(archive, extraction) if windows_update
            else _extract_verified_macos_archive(archive, extraction)
        )
        _verify_package_tree(package_root, tag[1:])

        executable = package_root / ("luma.exe" if windows_update else "luma")
        env = dict(os.environ)
        env["LUMA_NO_UPDATE_CHECK"] = "1"
        print("Running staged installation health check...")
        health = subprocess.run(
            [str(executable), "setup", "--check"], cwd=package_root,
            env=env, capture_output=True, text=True, timeout=45,
        )
        if health.returncode:
            raise ValueError("downloaded package health check failed: " + (health.stderr or health.stdout)[-1200:])
        try:
            answer = input(f"Install LUMA {tag} now? The current installation will be backed up. [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            print("Update cancelled. No installed files were changed.")
            return 0
        print("Starting the detached update helper...")
        if windows_update:
            _schedule_windows_activation(package_root, root, workspace)
        else:
            _schedule_macos_activation(package_root, root, workspace)
        keep_workspace = True
        print(f"Verified LUMA {tag} is staged. Activation starts after this process exits.")
        return 0
    except (OSError, ValueError, EOFError, RuntimeError, zipfile.BadZipFile, zipfile.LargeZipFile, tarfile.TarError, urllib.error.URLError, subprocess.SubprocessError) as exc:
        print(f"LUMA update failed safely: {exc}", file=sys.stderr)
        return 1
    finally:
        if workspace is not None and not keep_workspace:
            shutil.rmtree(workspace, ignore_errors=True)


UPDATE_CHECK_INTERVAL = 24 * 60 * 60
RELEASES_URL = f"https://github.com/{REPOSITORY}/releases/latest"


def _update_state_path() -> Path:
    return user_config_dir() / "update-check.json"


def check_for_update_notice(now: float | None = None) -> str | None:
    """Check at most daily in packaged installations; never downloads or installs."""
    if not (getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None)):
        return None
    if os.environ.get("LUMA_NO_UPDATE_CHECK") == "1" or os.environ.get("CI"):
        return None
    current_time = time.time() if now is None else now
    state_path = _update_state_path()
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if current_time - float(state.get("last_checked", 0)) < UPDATE_CHECK_INTERVAL:
            return None
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    tag, _assets, error = latest_release(timeout=2)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = state_path.with_name(state_path.name + f".{os.getpid()}.tmp")
    try:
        temporary.write_text(json.dumps({
            "schema": 1, "last_checked": current_time, "latest_tag": tag, "error": bool(error),
        }), encoding="utf-8")
        os.replace(temporary, state_path)
    finally:
        temporary.unlink(missing_ok=True)
    installed = _version_tuple(__version__)
    available = _version_tuple(tag) if tag else None
    if installed is not None and available is not None and available > installed:
        return tag
    return None


def uninstall() -> int:
    root = installation_root()
    if not (getattr(sys, "frozen", False) or getattr(sys, "_MEIPASS", None)):
        print("Uninstall the Python package with your environment's package manager; source checkouts are not removed.", file=sys.stderr)
        return 1
    script = root / ("uninstall.ps1" if os.name == "nt" else "uninstall.sh")
    if not script.is_file():
        print(f"Uninstaller not found: {script}", file=sys.stderr)
        return 1
    print(f"This removes the LUMA application directory: {root}")
    print("Your LUMA user configuration and project files will be preserved.")
    if input("Type UNINSTALL LUMA to continue: ").strip() != "UNINSTALL LUMA":
        print("Uninstall cancelled.")
        return 1
    try:
        if os.name == "nt":
            subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), "-Confirmed"], creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0))
        else:
            subprocess.Popen(["sh", str(script), "--confirmed"], start_new_session=True)
    except OSError as exc:
        print(f"Could not start the uninstaller: {exc}", file=sys.stderr)
        return 1
    print("Uninstaller started. It will remove only this managed LUMA installation.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="luma setup", description="Inspect and safely maintain a LUMA installation.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="verify the installed distribution")
    group.add_argument("--repair", action="store_true", help="restore damaged managed files from verified local recovery copies")
    group.add_argument("--update", action="store_true", help="check for a newer official release; does not install it")
    group.add_argument("--uninstall", action="store_true", help="launch the distribution uninstaller after explicit confirmation")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    if args.repair:
        return repair()
    if args.update:
        return update_check()
    if args.uninstall:
        return uninstall()
    good, problems, root = inspect_installation()
    print(f"LUMA {__version__} setup manager")
    print(f"Installation: {root}")
    print(f"Configuration: {user_config_dir()}")
    print(f"Health: {'needs attention' if problems else 'OK'}")
    print("Run luma setup --check for details or luma doctor for diagnostics.")
    return 1 if problems else 0


def doctor() -> int:
    print("LUMA environment diagnostics")
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
