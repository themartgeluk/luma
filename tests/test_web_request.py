from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from luma.web import LumaWebApp, _parse_cookie_header


class WebRequestDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "public").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write_app(self, source: str) -> None:
        (self.root / "luma.toml").write_text(
            '[project]\nname = "request-test"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n',
            encoding="utf-8",
        )
        (self.root / "src" / "main.luma").write_text(source, encoding="utf-8")

    def test_request_exposes_repeated_query_values_and_route_metadata(self):
        self.write_app('''
function inspect(request)
    return json({
        query: request.query,
        query_all: request.query_all,
        route: request.route,
        is_api: request.is_api,
        body_size: request.body_size
    })
end
api("/search/{section}", "GET", inspect)
''')
        response = LumaWebApp(self.root).dispatch(
            "GET", "/search/books?q=first&q=second&blank=", {"X-Trace": "abc"}, b""
        )
        data = json.loads(response.body)
        self.assertEqual(data["query"], {"q": "second", "blank": ""})
        self.assertEqual(data["query_all"], {"q": ["first", "second"], "blank": [""]})
        self.assertEqual(data["route"], "/search/{section}")
        self.assertTrue(data["is_api"])
        self.assertEqual(data["body_size"], 0)

    def test_request_exposes_case_normalized_headers_and_parsed_cookies(self):
        self.write_app('''
function inspect(request)
    return json({
        trace: request.headers_normalized["x-trace"],
        session: request.cookies.session,
        quoted: request.cookies.quoted
    })
end
api("/inspect", "GET", inspect)
''')
        response = LumaWebApp(self.root).dispatch(
            "GET", "/inspect",
            {"X-TrAcE": "request-123", "Cookie": 'session=abc%20123; quoted="hello-world"'},
            b"",
        )
        self.assertEqual(json.loads(response.body), {
            "trace": "request-123", "session": "abc%20123", "quoted": "hello-world"
        })

    def test_form_preserves_repeated_values_and_last_value_compatibility(self):
        self.write_app('''
function inspect(request)
    return json({form: request.form, form_all: request.form_all, content_type: request.content_type, body_size: request.body_size})
end
api("/submit", "POST", inspect)
''')
        token = "test-csrf"
        response = LumaWebApp(self.root).dispatch(
            "POST", "/submit",
            {"Cookie": "luma_csrf=" + token, "X-CSRF-Token": token,
             "Content-Type": "application/x-www-form-urlencoded"},
            b"tag=one&tag=two&empty=",
        )
        data = json.loads(response.body)
        self.assertEqual(data["form"], {"tag": "two", "empty": ""})
        self.assertEqual(data["form_all"], {"tag": ["one", "two"], "empty": [""]})
        self.assertEqual(data["content_type"], "application/x-www-form-urlencoded")
        self.assertEqual(data["body_size"], len(b"tag=one&tag=two&empty="))

    def test_header_lookup_for_csrf_is_case_insensitive(self):
        self.write_app('''
function inspect(request)
    return json({ok: true})
end
api("/submit", "POST", inspect)
''')
        response = LumaWebApp(self.root).dispatch(
            "POST", "/submit",
            {"Cookie": "luma_csrf=token", "x-csrf-token": "token"},
            b"",
        )
        self.assertEqual(response.status, 200)

    def test_rejects_excessive_query_fields(self):
        self.write_app("""function home(request)
 return "ok"
end
api("/submit", "POST", home)""")
        target = "/?" + "&".join("k" + str(i) + "=v" for i in range(1001))
        response = LumaWebApp(self.root).dispatch("GET", target, {}, b"")
        self.assertEqual(response.status, 400)
        self.assertEqual(response.body, "Invalid request data")


    def test_rejects_excessive_form_fields(self):
        self.write_app('function home(request)\\n return "ok"\\nend\\napi("/submit", "POST", home)')
        token = "test-csrf"
        target = "&".join("k" + str(i) + "=v" for i in range(1001)).encode("ascii")
        response = LumaWebApp(self.root).dispatch(
            "POST", "/submit",
            {"Cookie": "luma_csrf=" + token, "X-CSRF-Token": token,
             "Content-Type": "application/x-www-form-urlencoded"},
            target,
        )
        self.assertEqual(response.status, 400)

    def test_rejects_invalid_utf8_in_query(self):
        self.write_app('function home(request)\n return "ok"\nend\nroute("/", home)')
        response = LumaWebApp(self.root).dispatch("GET", "/?q=%FF", {}, b"")
        self.assertEqual(response.status, 400)

    def test_cookie_parser_rejects_invalid_names_and_values(self):
        for value in ("bad name=value", "session=bad value", "session=bad\rvalue"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _parse_cookie_header(value)

    def test_cookie_parser_enforces_header_and_count_limits(self):
        with self.assertRaises(ValueError):
            _parse_cookie_header("x=" + ("a" * 8192))
        too_many = "; ".join("c" + str(i) + "=v" for i in range(101))
        with self.assertRaises(ValueError):
            _parse_cookie_header(too_many)

    def test_cookie_parser_keeps_last_duplicate_value(self):
        self.assertEqual(_parse_cookie_header("session=old; session=new"), {"session": "new"})


if __name__ == "__main__":
    unittest.main()
