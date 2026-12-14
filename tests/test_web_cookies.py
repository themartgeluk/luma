from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from luma.web import LumaWebApp, _cookie_header, _delete_cookie


class WebCookieHelperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "public").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write_app(self, source: str) -> None:
        (self.root / "luma.toml").write_text(
            '[project]\nname = "cookie-test"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n',
            encoding="utf-8",
        )
        (self.root / "src" / "main.luma").write_text(source, encoding="utf-8")

    def test_cookie_helper_is_available_in_luma_and_builds_header(self):
        self.write_app('''
function home(request)
    return json({
        header: cookie("session", "abc123", {
            path: "/",
            max_age: 3600,
            secure: true,
            http_only: true,
            same_site: "Lax"
        })
    })
end
api("/cookie", "GET", home)
''')
        response = LumaWebApp(self.root).dispatch("GET", "/cookie", {}, b"")
        self.assertEqual(json.loads(response.body)["header"],
                         "session=abc123; Path=/; Max-Age=3600; Secure; HttpOnly; SameSite=Lax")

    def test_delete_cookie_expires_cookie_and_keeps_scope(self):
        header = _delete_cookie("session", {"path": "/account", "domain": "example.com", "secure": True})
        self.assertEqual(
            header,
            "session=; Path=/account; Domain=example.com; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Secure",
        )

    def test_cookie_normalizes_expires_to_gmt(self):
        header = _cookie_header("session", "token", {"expires": "Wed, 21 Oct 2015 07:28:00 GMT"})
        self.assertIn("Expires=Wed, 21 Oct 2015 07:28:00 GMT", header)

    def test_cookie_rejects_unsafe_names_and_values(self):
        for name, value in (("bad name", "ok"), ("session", "bad value"), ("session", "bad;value"),
                            ("session", "bad\\rvalue"), ("session", "é")):
            with self.subTest(name=name, value=value):
                with self.assertRaises(ValueError):
                    _cookie_header(name, value)

    def test_cookie_rejects_unknown_options_and_invalid_types(self):
        cases = (
            {"unknown": True},
            {"secure": "yes"},
            {"http_only": 1},
            {"max_age": True},
            {"max_age": 2.5},
            {"path": "relative"},
            {"domain": "bad..example"},
            {"same_site": "Open"},
            {"expires": "not-a-date"},
        )
        for options in cases:
            with self.subTest(options=options):
                with self.assertRaises(ValueError):
                    _cookie_header("session", "token", options)

    def test_same_site_none_requires_secure(self):
        with self.assertRaisesRegex(ValueError, "SameSite=None"):
            _cookie_header("session", "token", {"same_site": "None"})
        self.assertIn("SameSite=None", _cookie_header(
            "session", "token", {"same_site": "None", "secure": True}
        ))

    def test_cookie_prefix_requirements_are_enforced(self):
        with self.assertRaisesRegex(ValueError, "__Secure-"):
            _cookie_header("__Secure-session", "token")
        with self.assertRaisesRegex(ValueError, "__Host-"):
            _cookie_header("__Host-session", "token", {"secure": True, "path": "/account"})
        self.assertIn("__Host-session=token", _cookie_header(
            "__Host-session", "token", {"secure": True, "path": "/"}
        ))

    def test_cookie_header_length_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "too large"):
            _cookie_header("session", "a" * 3800, {"path": "/" * 1024})

    def test_delete_cookie_is_exposed_to_luma(self):
        self.write_app('''
function home(request)
    return json({header: delete_cookie("session", {path: "/", secure: true, http_only: true})})
end
api("/logout", "GET", home)
''')
        response = LumaWebApp(self.root).dispatch("GET", "/logout", {}, b"")
        header = json.loads(response.body)["header"]
        self.assertIn("Max-Age=0", header)
        self.assertIn("HttpOnly", header)
        self.assertIn("Secure", header)


if __name__ == "__main__":
    unittest.main()
