from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from luma.web import LumaWebApp, Response


class WebResponseValidationTests(unittest.TestCase):
    def test_accepts_valid_response_metadata(self):
        response = Response(
            body="ok",
            status=201,
            headers={
                "Location": "/created/42",
                "Cache-Control": "no-store",
                "X-Request-Note": "created\tby LUMA",
                "Set-Cookie": "session=abc; Path=/; HttpOnly; SameSite=Lax",
            },
            content_type="application/json; charset=utf-8",
        )
        self.assertEqual(response.status, 201)
        self.assertEqual(response.headers["Location"], "/created/42")

    def test_luma_response_helpers_do_not_coerce_invalid_status_types(self):
        cases = (
            ('return json({ok: true}, "200")',),
            ('return respond("ok", "201")',),
            ('return redirect("/local", "302")',),
            ('return json({ok: true}, 200.5)',),
        )
        for (statement,) in cases:
            with self.subTest(statement=statement), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / "src").mkdir()
                (root / "public").mkdir()
                (root / "luma.toml").write_text(
                    '[project]\nname = "response-test"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n',
                    encoding="utf-8",
                )
                (root / "src" / "main.luma").write_text(
                    "function home(request)\n    " + statement + "\nend\nroute(\"/\", home)",
                    encoding="utf-8",
                )
                response = LumaWebApp(root, dev=True).dispatch("GET", "/", {}, b"")
                self.assertEqual(response.status, 500)
                self.assertIn("response status must be an integer", response.body)

    def test_rejects_status_outside_http_range(self):
        for status in (0, 99, 100, 101, 199, 600, 700, -1):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "status"):
                Response(status=status)

    def test_rejects_bodies_for_no_content_statuses(self):
        for status in (204, 205, 304):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "cannot contain a body"):
                Response(status=status, body="not empty")

    def test_allows_empty_no_content_responses(self):
        for status in (204, 205, 304):
            with self.subTest(status=status):
                self.assertEqual(Response(status=status).body, "")

    def test_rejects_non_object_headers(self):
        for headers in (None, [], "X-Test: value"):
            with self.subTest(headers=headers), self.assertRaisesRegex(ValueError, "headers must be an object"):
                Response(headers=headers)

    def test_rejects_non_integer_and_boolean_status(self):
        for status in (True, False, 200.0, "200", None):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "status"):
                Response(status=status)

    def test_rejects_non_text_body(self):
        for body in ([], {}, 42, object()):
            with self.subTest(body=type(body).__name__), self.assertRaisesRegex(ValueError, "body"):
                Response(body=body)

    def test_rejects_invalid_content_type(self):
        for content_type in ("", "text/html\r\nX-Evil: yes", "text/html\nInjected: yes", None):
            with self.subTest(content_type=content_type), self.assertRaisesRegex(ValueError, "content type"):
                Response(content_type=content_type)

    def test_rejects_invalid_header_names(self):
        for name in ("Bad Header", "X-Test\r\nInjected", "X:Other", ""):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "header name"):
                Response(headers={name: "value"})

    def test_rejects_header_value_line_breaks_and_controls(self):
        for value in ("ok\r\nInjected: yes", "ok\nInjected: yes", "bad\x00value", "bad\x7fvalue"):
            with self.subTest(value=repr(value)), self.assertRaisesRegex(ValueError, "control characters"):
                Response(headers={"X-Test": value})

    def test_allows_horizontal_tab_in_header_value(self):
        response = Response(headers={"X-Note": "one\ttwo"})
        self.assertEqual(response.headers["X-Note"], "one\ttwo")

    def test_rejects_non_string_header_values(self):
        with self.assertRaisesRegex(ValueError, "must be strings"):
            Response(headers={"X-Count": 3})

    def test_rejects_response_metadata_over_configured_limits(self):
        with self.assertRaisesRegex(ValueError, "100 headers"):
            Response(headers={f"X-{index}": "v" for index in range(101)})
        with self.assertRaisesRegex(ValueError, "header name"):
            Response(headers={"X" * 257: "v"})
        with self.assertRaisesRegex(ValueError, "control characters"):
            Response(headers={"X-Large": "v" * 8193})
        with self.assertRaisesRegex(ValueError, "content type"):
            Response(content_type="x" * 513)

    def test_rejects_server_managed_headers_case_insensitively(self):
        names = (
            "Content-Type", "content-length", "Transfer-Encoding", "Connection",
            "Date", "Server", "Content-Security-Policy", "X-Frame-Options", "Keep-Alive", "Proxy-Connection", "TE", "Trailer", "Upgrade",
        )
        for name in names:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "managed by"):
                Response(headers={name: "override"})


if __name__ == "__main__":
    unittest.main()
