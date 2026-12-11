from __future__ import annotations

import unittest

from luma.cli import compile_source
from luma.errors import RuntimeLumaError
from luma.interpreter import Interpreter
from luma.plugin_api import (
    PLUGIN_API_VERSION,
    PluginHost,
    PluginHostError,
    PluginPermissionError,
)


class PluginHostTests(unittest.TestCase):
    def run_luma(self, source: str, host: PluginHost | None = None) -> list[str]:
        output: list[str] = []
        program = compile_source(source, "plugin-host-test.luma")
        Interpreter(output.append, source=source, filename="plugin-host-test.luma",
                    plugin_host=host).run(program)
        return output

    def test_api_is_versioned_and_host_function_is_callable_from_luma(self):
        host = PluginHost()
        host.register_function("math_tools", "add", lambda left, right: left + right,
                               minimum=2, maximum=2)
        self.assertEqual(PLUGIN_API_VERSION, "1")
        self.assertEqual(host.api_version, "1")
        self.assertEqual(self.run_luma("say plugins.math_tools.add(20, 22)", host), ["42"])

    def test_capability_must_be_granted_before_registration(self):
        denied = PluginHost()
        with self.assertRaises(PluginPermissionError):
            denied.register_function("workspace", "read", lambda: "secret",
                                     capability="workspace.read")
        allowed = PluginHost(granted_capabilities={"workspace.read"})
        allowed.register_function("workspace", "read", lambda: "ok",
                                  capability="workspace.read")
        self.assertEqual(self.run_luma('say plugins.workspace.read()', allowed), ["ok"])

    def test_function_arity_is_checked_by_luma_runtime(self):
        host = PluginHost()
        host.register_function("math_tools", "add", lambda a, b: a + b,
                               minimum=2, maximum=2)
        with self.assertRaises(RuntimeLumaError):
            self.run_luma("say plugins.math_tools.add(1)", host)

    def test_invalid_identifiers_and_duplicate_functions_are_rejected(self):
        host = PluginHost()
        with self.assertRaises(PluginHostError):
            host.register_function("../escape", "run", lambda: None)
        with self.assertRaises(PluginHostError):
            host.register_function("valid_plugin", "not-valid", lambda: None)
        host.register_function("valid_plugin", "run", lambda: None)
        with self.assertRaises(PluginHostError):
            host.register_function("valid_plugin", "run", lambda: None)

    def test_callback_must_be_callable_and_arity_must_be_valid(self):
        host = PluginHost()
        with self.assertRaises(PluginHostError):
            host.register_function("valid_plugin", "run", "not callable")
        with self.assertRaises(PluginHostError):
            host.register_function("valid_plugin", "run", lambda: None, minimum=-1)
        with self.assertRaises(PluginHostError):
            host.register_function("valid_plugin", "run", lambda: None, minimum=2, maximum=1)

    def test_capability_grant_input_must_be_a_collection_of_identifiers(self):
        with self.assertRaises(PluginHostError):
            PluginHost(granted_capabilities="workspace.read")
        with self.assertRaises(PluginHostError):
            PluginHost(granted_capabilities={"Workspace.Read"})

    def test_interpreter_without_host_has_no_plugin_namespace(self):
        with self.assertRaises(RuntimeLumaError):
            self.run_luma("say plugins.missing.run()")

    def test_luma_cannot_reassign_registered_plugin_functions(self):
        host = PluginHost()
        host.register_function("sample", "run", lambda: "safe")
        with self.assertRaises(RuntimeLumaError):
            self.run_luma('set plugins.sample.run = "replaced"\nsay plugins.sample.run()', host)

    def test_host_snapshot_does_not_change_after_interpreter_creation(self):
        host = PluginHost()
        host.register_function("sample", "first", lambda: "first")
        output: list[str] = []
        source = "say plugins.sample.first()"
        interpreter = Interpreter(output.append, source=source, filename="plugin-host-test.luma",
                                  plugin_host=host)
        host.register_function("sample", "second", lambda: "second")
        interpreter.run(compile_source(source, "plugin-host-test.luma"))
        self.assertEqual(output, ["first"])


if __name__ == "__main__":
    unittest.main()
