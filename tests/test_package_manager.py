from __future__ import annotations
import hashlib, io, json, os, tarfile, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 uses the project's tomli dependency.
    import tomli as tomllib

from luma.package_manager import (LPMError, MAX_ARCHIVE_BYTES, PackageManager, Registry, create_archive,
                                  parse_version, satisfies, read_toml, read_credentials, save_credential, dump_manifest, validate_manifest)
from luma.cli import compile_source
from luma.interpreter import Interpreter

class LPMTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.registry_path=self.root/"registry";self.registry_path.mkdir()
        self.registry_url=self.registry_path.as_uri()
    def tearDown(self): self.temp.cleanup()
    def make_package(self,name="greeting",version="1.0.0",body='export function hello()\n    return "Hello from package"\nend\n',dependencies=None):
        root=self.root/"packages-src"/name
        (root/"src").mkdir(parents=True,exist_ok=True)
        (root/"luma.toml").write_text(
            '[project]\nname = "'+name+'"\nversion = "'+version+'"\ndescription = "test package"\nentry-point = "src/main.luma"\n',
            encoding="utf-8")
        (root/"src"/"main.luma").write_text(body,encoding="utf-8")
        if dependencies:
            with (root/"luma.toml").open("a",encoding="utf-8") as f:
                f.write('\n[dependencies]\n')
                for dep,req in dependencies.items(): f.write(f'{dep} = "{req}"\n')
        archive=create_archive(root)
        Registry(self.registry_url).publish({"name":name,"version":version,"description":"test package","dependencies":dependencies or {}},archive)
        return root
    def make_project(self):
        self.root.joinpath("luma.toml").write_text(
            '[project]\nname = "demo"\nversion = "1.0.0"\ndescription = "test"\nentry-point = "main.luma"\n'
            f'\n[registry]\nurl = "{self.registry_url}"\n',encoding="utf-8")
        return PackageManager(self.root,output=lambda _:None)
    def test_init_creates_complete_package_scaffold(self):
        manager=PackageManager(self.root,output=lambda _:None)
        manager.init("scaffold")
        for relative in ("luma.toml","README.md","LICENSE","src/main.luma","examples/README.md","tests/README.md","docs/README.md"):
            self.assertTrue((self.root/relative).is_file(),relative)
        manifest=read_toml(self.root/"luma.toml")
        self.assertEqual(manifest["project"]["entry-point"],"src/main.luma")
        self.assertEqual(manifest["project"]["license"],"MIT")

    def test_registry_credentials_are_scoped_and_can_be_removed(self):
        config=self.root/"config"
        with patch.dict(os.environ,{"XDG_CONFIG_HOME":str(config)}):
            save_credential(self.registry_url,"a"*64)
            self.assertEqual(read_credentials()[self.registry_url+"/"],"a"*64)
            save_credential(self.registry_url,None)
            self.assertNotIn(self.registry_url+"/",read_credentials())

    def test_login_verifies_before_persisting_token(self):
        manager=self.make_project()
        with patch.dict(os.environ,{"XDG_CONFIG_HOME":str(self.root/"config")}):
            with patch("luma.package_manager.getpass.getpass",return_value="b"*64):
                with patch.object(manager.registry,"whoami",return_value="tester"):
                    manager.login()
            self.assertEqual(read_credentials()[self.registry_url+"/"],"b"*64)

    def test_plugin_metadata_round_trips_without_loading_code(self):
        manifest={"project":{"name":"editor_tools","version":"1.0.0","entry-point":"src/main.luma"},
                  "plugin":{"api-version":"1","kind":"ide","entry-point":"plugin/main.luma","requires-luma":"*",
                            "permissions":["workspace.read"],"capabilities":["color-palette"]}}
        encoded=dump_manifest(manifest)
        decoded=tomllib.loads(encoded)
        self.assertEqual(decoded["plugin"],manifest["plugin"])
        self.assertEqual(validate_manifest(decoded,package=True),("editor_tools","1.0.0"))
        decoded["plugin"]["entry-point"]="../escape.luma"
        with self.assertRaises(LPMError):
            validate_manifest(decoded,package=True)

    def test_plugin_manifest_rejects_incomplete_unknown_and_duplicate_fields(self):
        base={"project":{"name":"editor_tools","version":"1.0.0","entry-point":"src/main.luma"}}
        with self.assertRaisesRegex(LPMError,"Missing required plugin field"):
            validate_manifest({**base,"plugin":{}},package=True)
        valid={"api-version":"1","kind":"ide","entry-point":"plugin/main.luma"}
        with self.assertRaisesRegex(LPMError,"Unknown plugin field"):
            validate_manifest({**base,"plugin":{**valid,"exec":"plugin.py"}},package=True)
        with self.assertRaisesRegex(LPMError,"must not contain duplicates"):
            validate_manifest({**base,"plugin":{**valid,"capabilities":["editor.panel","editor.panel"]}},package=True)
        with self.assertRaisesRegex(LPMError,"lowercase identifiers"):
            validate_manifest({**base,"plugin":{**valid,"permissions":[""]}},package=True)
        with self.assertRaisesRegex(LPMError,"at most 32"):
            validate_manifest({**base,"plugin":{**valid,"capabilities":[f"capability.item{i}" for i in range(33)]}},package=True)

    def test_publish_rejects_missing_plugin_entry_point(self):
        package=self.make_package()
        manifest=package/"luma.toml"
        with manifest.open("a",encoding="utf-8") as stream:
            stream.write('\n[plugin]\napi-version = "1"\nkind = "ide"\nentry-point = "plugin/missing.luma"\n')
        manager=PackageManager(package,output=lambda _:None)
        with self.assertRaisesRegex(LPMError,"Plugin entry point does not exist"):
            manager.publish()

    def test_install_rejects_missing_plugin_entry_point(self):
        package=self.root/"plugin-src"
        (package/"src").mkdir(parents=True)
        (package/"src"/"main.luma").write_text('say "package"\n',encoding="utf-8")
        (package/"luma.toml").write_text(
            '[project]\nname = "plugin_demo"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n'
            '\n[plugin]\napi-version = "1"\nkind = "ide"\nentry-point = "plugin/missing.luma"\n',
            encoding="utf-8")
        archive=create_archive(package)
        Registry(self.registry_url).publish(
            {"name":"plugin_demo","version":"1.0.0","description":"plugin fixture","dependencies":{}},
            archive)
        manager=self.make_project()
        with self.assertRaisesRegex(LPMError,"missing plugin entry point"):
            manager.install(["plugin_demo"])

    def test_plugin_discovery_lists_installed_plugins_without_execution(self):
        manager=self.make_project()
        plugin_dir=manager.store/"editor_tools"/"1.0.0"
        (plugin_dir/"plugin").mkdir(parents=True)
        (plugin_dir/"src").mkdir()
        (plugin_dir/"src"/"main.luma").write_text('say "PACKAGE ENTRY EXECUTED"\n',encoding="utf-8")
        (plugin_dir/"plugin"/"main.luma").write_text('say "PLUGIN ENTRY EXECUTED"\n',encoding="utf-8")
        (plugin_dir/"luma.toml").write_text(
            '[project]\nname = "editor_tools"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n'
            '\n[plugin]\napi-version = "1"\nkind = "ide"\nentry-point = "plugin/main.luma"\n'
            'permissions = ["workspace.read"]\ncapabilities = ["editor.panel"]\n',
            encoding="utf-8")
        output=[]
        manager.output=output.append
        found=manager.plugins()
        self.assertEqual(len(found),1)
        self.assertEqual(found[0]["name"],"editor_tools")
        self.assertEqual(found[0]["kind"],"ide")
        self.assertEqual(found[0]["status"],"validated; not loaded")
        self.assertTrue(any("Installed LUMA plugins" in line for line in output))
        self.assertFalse(any("EXECUTED" in line for line in output))

    def test_plugin_discovery_reports_missing_entry_point(self):
        manager=self.make_project()
        plugin_dir=manager.store/"broken_plugin"/"1.0.0"
        plugin_dir.mkdir(parents=True)
        (plugin_dir/"luma.toml").write_text(
            '[project]\nname = "broken_plugin"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n'
            '\n[plugin]\napi-version = "1"\nkind = "tooling"\nentry-point = "plugin/missing.luma"\n',
            encoding="utf-8")
        output=[]
        manager.output=output.append
        self.assertEqual(manager.plugins(),[])
        self.assertTrue(any("invalid plugin package" in line for line in output))

    def test_file_registry_uri_resolves_to_native_absolute_path(self):
        registry=Registry(self.registry_url)
        self.assertEqual(registry._local_root(),self.registry_path.resolve())

    def test_local_registry_publish_and_search_use_native_path(self):
        self.make_package()
        registry=Registry(self.registry_url)
        archive=self.registry_path / "packages" / "greeting" / "1.0.0.tar.gz"
        self.assertTrue(archive.is_file())
        self.assertEqual([item["name"] for item in registry.search("greeting")],["greeting"])

    def test_semver_ranges(self):
        self.assertTrue(satisfies("1.8.2","^1.2.0"))
        self.assertFalse(satisfies("2.0.0","^1.2.0"))
        self.assertTrue(satisfies("1.4.0","~1.2.0") is False)
        self.assertTrue(satisfies("1.2.9","~1.2.0"))
        self.assertEqual(parse_version("2.3.4"),(2,3,4))
        with self.assertRaises(LPMError):parse_version("1.2")
    def test_init_creates_manifest_and_refuses_overwrite(self):
        manager=PackageManager(self.root,output=lambda _:None)
        manager.init("sample")
        self.assertTrue((self.root/"luma.toml").is_file())
        with self.assertRaises(LPMError):manager.init("again")
    def test_publish_install_lock_and_real_import(self):
        self.make_package()
        manager=self.make_project()
        manager.install(["greeting"])
        lock=(self.root/"luma.lock").read_text()
        self.assertIn('version = "1.0.0"',lock)
        self.assertTrue((self.root/".luma/packages/greeting/1.0.0/src/main.luma").is_file())
        main=self.root/"main.luma"
        source="import greeting\nsay greeting.hello()"
        main.write_text(source,encoding="utf-8")
        output=[]
        Interpreter(output.append,source=source,filename=str(main)).run(compile_source(source,str(main)))
        self.assertEqual(output,["Hello from package"])
        manager.install([])
        self.assertEqual((self.root/"luma.lock").read_text(),lock)
    def test_uninstall_removes_package_and_lock_entry(self):
        self.make_package();manager=self.make_project();manager.install(["greeting"])
        manager.uninstall(["greeting"])
        self.assertFalse((self.root/".luma/packages/greeting").exists())
        self.assertNotIn('name = "greeting"',(self.root/"luma.lock").read_text())
    def test_duplicate_publish_is_rejected(self):
        package=self.make_package()
        manager=self.make_project()
        manager.root=package
        manager.manifest_path=package/"luma.toml"
        manager.lock_path=package/"luma.lock"
        manager.data=read_toml(package/"luma.toml")
        manager.registry=Registry(self.registry_url)
        with self.assertRaises(LPMError):manager.publish()
    def test_missing_package_is_not_faked(self):
        manager=self.make_project()
        with self.assertRaises(LPMError):manager.install(["not-real"])
    def test_dependency_conflict_is_reported(self):
        self.make_package("shared","1.0.0")
        self.make_package("shared","2.0.0")
        self.make_package("left","1.0.0",dependencies={"shared":"^1.0.0"})
        self.make_package("right","1.0.0",dependencies={"shared":"^2.0.0"})
        manager=self.make_project()
        with self.assertRaises(LPMError):manager.install(["left","right"])
    def test_integrity_mismatch_is_rejected(self):
        self.make_package()
        manager=self.make_project()
        info=manager._resolve({"greeting":"*"})["greeting"]
        info["sha256"]="0"*64
        with self.assertRaises(LPMError):manager._install_one("greeting",info)
    def test_registry_resource_size_is_bounded_before_read(self):
        registry = Registry(self.registry_url)
        oversized = self.registry_path / "oversized.bin"
        with oversized.open("wb") as stream:
            stream.truncate(MAX_ARCHIVE_BYTES + 1)
        with self.assertRaisesRegex(LPMError, "50 MiB download limit"):
            registry._read("oversized.bin")

    def test_archive_path_traversal_is_rejected(self):
        manager=self.make_project()
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w:gz") as tar:
            info=tarfile.TarInfo("../escape.txt");data=b"bad";info.size=len(data);tar.addfile(info,io.BytesIO(data))
        archive=buf.getvalue()
        Registry(self.registry_url)._write_local("packages/greeting/1.0.0.tar.gz",archive)
        fake={"version":"1.0.0","archive":"packages/greeting/1.0.0.tar.gz","sha256":hashlib.sha256(archive).hexdigest()}
        with self.assertRaises(LPMError):manager._install_one("greeting",fake)
        self.assertFalse((self.root/"escape.txt").exists())
    def test_archive_duplicate_paths_are_rejected(self):
        manager=self.make_project()
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w:gz") as tar:
            for _ in range(2):
                info=tarfile.TarInfo("duplicate.txt");data=b"x";info.size=len(data)
                tar.addfile(info,io.BytesIO(data))
        archive=buf.getvalue()
        Registry(self.registry_url)._write_local("packages/greeting/duplicate.tar.gz",archive)
        fake={"version":"1.0.0","archive":"packages/greeting/duplicate.tar.gz","sha256":hashlib.sha256(archive).hexdigest()}
        with self.assertRaisesRegex(LPMError,"Duplicate archive path"):
            manager._install_one("greeting",fake)

    def test_archive_entry_count_is_bounded(self):
        manager=self.make_project()
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w:gz") as tar:
            for index in range(10_001):
                tar.addfile(tarfile.TarInfo(f"empty/{index}"))
        archive=buf.getvalue()
        Registry(self.registry_url)._write_local("packages/greeting/many.tar.gz",archive)
        fake={"version":"1.0.0","archive":"packages/greeting/many.tar.gz","sha256":hashlib.sha256(archive).hexdigest()}
        with self.assertRaisesRegex(LPMError,"more than 10,000 entries"):
            manager._install_one("greeting",fake)

    def test_lockfile_pins_exact_version(self):
        self.make_package("greeting","1.0.0")
        manager=self.make_project();manager.install(["greeting"])
        self.make_package("greeting","1.1.0")
        manager.install([])
        self.assertIn('version = "1.0.0"',(self.root/"luma.lock").read_text())
        manager.install([],update=True)
        self.assertIn('version = "1.1.0"',(self.root/"luma.lock").read_text())
    def test_cli_installs_and_imports_package(self):
        self.make_package()
        from luma.package_manager import main
        with patch("pathlib.Path.cwd",return_value=self.root), patch.dict(os.environ,{"LUMA_REGISTRY":self.registry_url}):
            self.assertEqual(main(["init","demo"]),0)
            self.assertEqual(main(["install","greeting"]),0)
        source='import greeting\nsay greeting.hello()'
        entry=self.root/"main.luma";entry.write_text(source,encoding="utf-8")
        output=[]
        Interpreter(output.append,source=source,filename=str(entry)).run(compile_source(source,str(entry)))
        self.assertEqual(output,["Hello from package"])
    def test_locked_install_works_offline_from_cache(self):
        self.make_package()
        manager=self.make_project()
        manager.install(["greeting"])
        import shutil
        shutil.rmtree(self.registry_path)
        manager.install([])
        self.assertTrue((self.root/".luma/packages/greeting/1.0.0/src/main.luma").is_file())
    def test_cli_version_and_manifest_error(self):
        from luma.package_manager import main
        self.assertEqual(main(["version"]),0)
        with patch("pathlib.Path.cwd",return_value=self.root):
            self.assertEqual(main(["list"]),1)

if __name__=="__main__": unittest.main()
