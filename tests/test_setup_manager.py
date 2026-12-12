from __future__ import annotations

import contextlib
import hashlib
import io
import json
import io
import tarfile
import tempfile
import zipfile
import unittest
from pathlib import Path
from unittest.mock import patch

from luma import setup_manager


class SetupManagerTests(unittest.TestCase):
    def test_manifest_paths_reject_traversal_and_absolute_paths(self):
        for value in ("../outside", "/etc/passwd", "C:/Windows/file", r"..\\outside"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                setup_manager._safe_relative(value)

    def test_inside_rejects_symlink_components(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outside = root.parent / (root.name + "-outside")
            outside.mkdir()
            try:
                try:
                    (root / "link").symlink_to(outside, target_is_directory=True)
                except (OSError, NotImplementedError):
                    self.skipTest("directory symlinks are unavailable on this runner")
                with self.assertRaises(ValueError):
                    setup_manager._inside(root, "link/secret.txt")
            finally:
                outside.rmdir()

    def _portable_fixture(self, root: Path) -> tuple[Path, Path]:
        runtime = root / "share" / "luma" / "native" / "runtime"
        recovery = root / "share" / "luma" / "recovery" / "native" / "runtime"
        runtime.mkdir(parents=True)
        recovery.mkdir(parents=True)
        files = []
        for name in setup_manager.RUNTIME_FILES:
            data = ("runtime source: " + name + "\n").encode()
            target = runtime / name
            backup = recovery / name
            target.write_bytes(data)
            backup.write_bytes(data)
            files.append({
                "path": target.relative_to(root).as_posix(),
                "sha256": hashlib.sha256(data).hexdigest(),
                "recovery": backup.relative_to(root).as_posix(),
            })
        (root / setup_manager.MANIFEST_NAME).write_text(json.dumps({
            "schema": 1, "product": "LUMA", "version": "test", "files": files
        }), encoding="utf-8")
        return runtime, recovery

    def test_check_reports_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, _ = self._portable_fixture(root)
            damaged = runtime / setup_manager.RUNTIME_FILES[0]
            damaged.write_text("tampered", encoding="utf-8")
            with (
                patch.object(setup_manager, "installation_root", return_value=root),
                patch.object(setup_manager, "_runtime_directory", return_value=runtime),
                patch.object(setup_manager.shutil, "which", return_value=None),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()) as errors,
            ):
                status = setup_manager.check()
            self.assertEqual(status, 1)
            self.assertIn("Checksum mismatch", errors.getvalue())

    def test_repair_restores_only_manifest_managed_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, _ = self._portable_fixture(root)
            damaged = runtime / setup_manager.RUNTIME_FILES[0]
            damaged.write_text("corrupt", encoding="utf-8")
            unrelated = root / "user-project.txt"
            unrelated.write_text("keep me", encoding="utf-8")
            with (
                patch.object(setup_manager, "installation_root", return_value=root),
                patch.object(setup_manager, "_runtime_directory", return_value=runtime),
                patch.object(setup_manager.shutil, "which", return_value=None),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                status = setup_manager.repair()
            self.assertEqual(status, 0)
            self.assertEqual(damaged.read_text(encoding="utf-8"), "runtime source: " + damaged.name + chr(10))
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep me")

    def test_repair_preserves_unrelated_predictable_temp_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, _ = self._portable_fixture(root)
            damaged = runtime / setup_manager.RUNTIME_FILES[0]
            damaged.write_text("corrupt", encoding="utf-8")
            unrelated = Path(str(damaged) + ".luma-repair-tmp")
            unrelated.write_text("user data", encoding="utf-8")
            with (
                patch.object(setup_manager, "installation_root", return_value=root),
                patch.object(setup_manager, "_runtime_directory", return_value=runtime),
                patch.object(setup_manager.shutil, "which", return_value=None),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                status = setup_manager.repair()
            self.assertEqual(status, 0)
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "user data")
            self.assertEqual(
                damaged.read_text(encoding="utf-8"),
                "runtime source: " + damaged.name + chr(10),
            )

    def test_repair_refuses_missing_or_untrusted_recovery_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, recovery = self._portable_fixture(root)
            damaged = runtime / setup_manager.RUNTIME_FILES[0]
            damaged.write_text("corrupt", encoding="utf-8")
            (recovery / damaged.name).write_text("untrusted", encoding="utf-8")
            with patch.object(setup_manager, "installation_root", return_value=root), \
                 contextlib.redirect_stdout(io.StringIO()), \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                status = setup_manager.repair()
            self.assertEqual(status, 1)
            self.assertEqual(damaged.read_text(encoding="utf-8"), "corrupt")
            self.assertIn("failed its checksum", errors.getvalue())

    def test_repair_restores_damaged_executable_from_recovery_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, recovery = self._portable_fixture(root)
            executable = root / "luma"
            executable_backup = recovery.parent.parent / "bin" / "luma"
            executable_backup.parent.mkdir(parents=True)
            executable_backup.write_bytes(b"known-good executable")
            executable.write_bytes(b"damaged executable")
            executable_backup.chmod(0o755)
            executable.chmod(0o644)
            manifest_path = root / setup_manager.MANIFEST_NAME
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["executable"] = {
                "path": "luma",
                "sha256": hashlib.sha256(b"known-good executable").hexdigest(),
            }
            data["files"].append({
                "path": "luma",
                "sha256": hashlib.sha256(b"known-good executable").hexdigest(),
                "recovery": executable_backup.relative_to(root).as_posix(),
            })
            manifest_path.write_text(json.dumps(data), encoding="utf-8")
            with (
                patch.object(setup_manager, "installation_root", return_value=root),
                patch.object(setup_manager, "_runtime_directory", return_value=runtime),
                patch.object(setup_manager.shutil, "which", return_value=None),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                status = setup_manager.repair()
            self.assertEqual(status, 0)
            self.assertEqual(executable.read_bytes(), b"known-good executable")
            self.assertEqual(
                executable.stat().st_mode & 0o111,
                executable_backup.stat().st_mode & 0o111,
            )

    def test_release_version_comparison_and_platform_asset_mapping(self):
        self.assertEqual(setup_manager._version_tuple("v1.2.3"), (1, 2, 3))
        self.assertIsNone(setup_manager._version_tuple("1.2.4-rc.1"))
        self.assertIsNone(setup_manager._version_tuple("nightly"))
        with (
            patch.object(setup_manager.platform, "system", return_value="Linux"),
            patch.object(setup_manager.platform, "machine", return_value="x86_64"),
        ):
            self.assertEqual(setup_manager._release_asset_name(), "Linux-X64.tar.gz")

    def test_invalid_manifest_is_not_treated_as_empty_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / setup_manager.MANIFEST_NAME).write_text(
                json.dumps({"schema": 1, "product": "LUMA", "files": ["bad"]}),
                encoding="utf-8",
            )
            with self.assertRaises((ValueError, TypeError)):
                setup_manager._manifest(root)


    def test_update_notice_is_throttled_and_only_reports_newer_release(self):
        with tempfile.TemporaryDirectory() as temp:
            state = Path(temp) / "update-check.json"
            with (
                patch.object(setup_manager, "_update_state_path", return_value=state),
                patch.object(setup_manager, "latest_release", return_value=("v9.0.0", [], None)) as release,
                patch.object(setup_manager, "__version__", "1.2.0"),
                patch.object(setup_manager.sys, "frozen", True, create=True),
                patch.dict(setup_manager.os.environ, {}, clear=True),
            ):
                notice = setup_manager.check_for_update_notice(now=100000)
                self.assertEqual(notice, "v9.0.0")
                self.assertIsNone(setup_manager.check_for_update_notice(now=100001))
                release.assert_called_once()

    def test_update_notice_skips_source_checkouts(self):
        with (
            patch.object(setup_manager.sys, "frozen", False, create=True),
            patch.object(setup_manager, "latest_release") as release,
        ):
            self.assertIsNone(setup_manager.check_for_update_notice(now=100000))
            release.assert_not_called()

    def test_update_command_refuses_source_checkout_without_network_access(self):
        with (
            patch.object(setup_manager.sys, "frozen", False, create=True),
            patch.object(setup_manager, "_release_details") as release,
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            status = setup_manager.update_command([])
        self.assertEqual(status, 1)
        self.assertIn("official managed portable installation", errors.getvalue())
        release.assert_not_called()



    def test_release_manifest_rejects_bad_signature(self):
        manifest = json.dumps({
            "schema": 1, "product": "LUMA", "tag": "v1.3.0",
            "assets": [{"name": "luma.zip", "sha256": "0" * 64, "size": 1}],
        }).encode()
        with self.assertRaisesRegex(ValueError, "signature verification failed"):
            setup_manager._verify_release_manifest(manifest, "A" * 88, b"\\x01" * 32)

    def test_windows_update_archive_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("../outside.txt", "not allowed")
            with self.assertRaisesRegex(ValueError, "path traversal"):
                setup_manager._extract_verified_windows_archive(archive, root / "out")

    def test_windows_update_archive_extracts_expected_package_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "good.zip"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("luma/luma-install.json", "{}")
                bundle.writestr("luma/install.ps1", "Write-Host ready")
            extracted = setup_manager._extract_verified_windows_archive(archive, root / "out")
            self.assertEqual(extracted, root / "out" / "luma")
            self.assertTrue((extracted / "install.ps1").is_file())



    def test_macos_update_archive_rejects_links_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad.tar.gz"
            with tarfile.open(archive, "w:gz") as bundle:
                item = tarfile.TarInfo("../outside.txt")
                payload = b"no"
                item.size = len(payload)
                bundle.addfile(item, io.BytesIO(payload))
            with self.assertRaisesRegex(ValueError, "unsafe path"):
                setup_manager._extract_verified_macos_archive(archive, root / "out")

    def test_macos_update_archive_extracts_expected_package_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "good.tar.gz"
            with tarfile.open(archive, "w:gz") as bundle:
                item = tarfile.TarInfo("luma/install.sh")
                payload = b"#!/bin/sh\\nexit 0\\n"
                item.size = len(payload)
                bundle.addfile(item, io.BytesIO(payload))
            extracted = setup_manager._extract_verified_macos_archive(archive, root / "out")
            self.assertEqual(extracted, root / "out" / "luma")
            self.assertTrue((extracted / "install.sh").is_file())



    def test_macos_update_archive_rejects_escaping_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "bad-link.tar.gz"
            with tarfile.open(archive, "w:gz") as bundle:
                item = tarfile.TarInfo("luma/escape")
                item.type = tarfile.SYMTYPE
                item.linkname = "../../outside"
                bundle.addfile(item)
            with self.assertRaisesRegex(ValueError, "symbolic link escapes"):
                setup_manager._extract_verified_macos_archive(archive, root / "out")



    def test_update_asset_redirect_rejects_non_github_hosts_and_http(self):
        handler = setup_manager._GitHubAssetRedirectHandler()
        with self.assertRaisesRegex(ValueError, "trusted HTTPS GitHub hosts"):
            handler.redirect_request(None, None, 302, "Found", {}, "https://example.com/payload.zip")
        with self.assertRaisesRegex(ValueError, "trusted HTTPS GitHub hosts"):
            handler.redirect_request(None, None, 302, "Found", {}, "http://release-assets.githubusercontent.com/payload.zip")

    def test_macos_update_archive_preserves_contained_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "symlink.tar.gz"
            with tarfile.open(archive, "w:gz") as bundle:
                item = tarfile.TarInfo("luma/real.txt")
                payload = b"safe"
                item.size = len(payload)
                bundle.addfile(item, io.BytesIO(payload))
                link = tarfile.TarInfo("luma/alias.txt")
                link.type = tarfile.SYMTYPE
                link.linkname = "real.txt"
                bundle.addfile(link)
            extracted = setup_manager._extract_verified_macos_archive(archive, root / "out")
            self.assertTrue((extracted / "alias.txt").is_symlink())
            self.assertEqual((extracted / "alias.txt").read_text(encoding="utf-8"), "safe")


if __name__ == "__main__":
    unittest.main()
