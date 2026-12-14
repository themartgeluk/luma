from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from luma.web import LumaWebApp


class WebComponentContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "public").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write_app(self, source: str) -> None:
        (self.root / "luma.toml").write_text(
            '[project]\nname = "component-test"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n',
            encoding="utf-8",
        )
        (self.root / "src" / "main.luma").write_text(source, encoding="utf-8")

    def test_registered_component_receives_props_and_children(self):
        self.write_app('''
function Card(props, children)
    return element("article", {class: "card"}, [
        element("h2", {}, [props.title]),
        element("div", {class: "card-body"}, children)
    ])
end
component("Card", Card)

function home(request)
    return page("Cards", use_component("Card", {title: "Reusable"}, [
        element("p", {}, ["Child content"])
    ]))
end
route("/", home)
''')
        response = LumaWebApp(self.root).dispatch("GET", "/", {}, b"")
        self.assertEqual(response.status, 200)
        self.assertIn('<article class="card">', response.body)
        self.assertIn("<h2>Reusable</h2>", response.body)
        self.assertIn('<div class="card-body"><p>Child content</p></div>', response.body)

    def test_components_can_nest_and_forward_children(self):
        self.write_app('''
function Badge(props, children)
    return element("span", {class: "badge"}, [props.label, children])
end
component("Badge", Badge)

function Panel(props, children)
    return element("section", {}, [
        element("h2", {}, [props.title]),
        use_component("Badge", {label: props.badge}, children)
    ])
end
component("Panel", Panel)

function home(request)
    return page("Nested", use_component("Panel", {title: "Panel title", badge: "New"},
        element("p", {}, ["Forwarded slot"])
    ))
end
route("/", home)
''')
        response = LumaWebApp(self.root).dispatch("GET", "/", {}, b"")
        self.assertEqual(response.status, 200)
        self.assertIn("<h2>Panel title</h2>", response.body)
        self.assertIn('<span class="badge">New<p>Forwarded slot</p></span>', response.body)

    def test_component_recursion_has_a_bounded_depth(self):
        self.write_app('''
function Loop(props, children)
    return use_component("Loop", props, children)
end
component("Loop", Loop)

function home(request)
    return page("Loop", use_component("Loop"))
end
route("/", home)
''')
        response = LumaWebApp(self.root, dev=True).dispatch("GET", "/", {}, b"")
        self.assertEqual(response.status, 500)
        self.assertIn("component nesting limit exceeded", response.body)

    def test_component_registration_rejects_non_function_handlers(self):
        self.write_app('''
component("Card", 42)
function home(request)
    return page("Home", "ok")
end
route("/", home)
''')
        with self.assertRaises(Exception) as caught:
            LumaWebApp(self.root)
        self.assertIn("component handler must be a LUMA function", str(caught.exception))

    def test_component_registration_rejects_duplicate_names(self):
        self.write_app('''
function First(props, children)
    return "first"
end
function Second(props, children)
    return "second"
end
component("Card", First)
component("Card", Second)
function home(request)
    return page("Home", "ok")
end
route("/", home)
''')
        with self.assertRaises(Exception) as caught:
            LumaWebApp(self.root)
        self.assertIn("duplicate LUMA component: Card", str(caught.exception))

    def test_component_registration_validates_public_names(self):
        self.write_app('''
function Card(props, children)
    return "card"
end
component("card", Card)
function home(request)
    return page("Home", "ok")
end
route("/", home)
''')
        with self.assertRaises(Exception) as caught:
            LumaWebApp(self.root)
        self.assertIn("component names must start with an uppercase letter", str(caught.exception))

    def test_component_output_must_be_renderable(self):
        self.write_app('''
function Invalid(props, children)
    return {unexpected: "object"}
end
component("Invalid", Invalid)
function home(request)
    return page("Home", use_component("Invalid"))
end
route("/", home)
''')
        response = LumaWebApp(self.root, dev=True).dispatch("GET", "/", {}, b"")
        self.assertEqual(response.status, 500)
        self.assertIn("components must return an element, children, or text", response.body)


if __name__ == "__main__":
    unittest.main()
