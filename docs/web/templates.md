# Templates and components

LUMA Web templates are element trees, not raw HTML strings. The element(tag, attributes, children) function creates a node. Attributes are an object; children can be text, nodes, or lists.

    function Greeting(name)
        return element("section", {class: "greeting"}, [
            element("h1", {}, ["Hello, {name}!"]),
            element("p", {}, ["Reusable server-rendered component."])
        ])
    end

    function home(request)
        return page("Home", element("main", {}, [Greeting("World")]))
    end

    route("/", home)

Components are ordinary LUMA functions, so they support parameters, imports, nesting, conditionals and loops. For dynamic lists, build a list of nodes and append with add.

HTML text and attribute values are escaped. Attribute names are validated and inline on* event attributes are rejected. Raw HTML injection is intentionally not exposed in the initial release. Void HTML elements are rendered without closing tags.

The current renderer accepts the full element tree as a return value. The initial grammar does not add indentation-based HTML tags or inline event-block syntax; this keeps existing LUMA programs and parser behavior compatible.
