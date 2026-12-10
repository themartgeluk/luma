# Getting started

Install LUMA 0.5.0 or newer, then create and run a project:

    luma web init my-website
    cd my-website
    luma web dev

Open the local URL printed by the server (default port 3000). The generated project includes an empty luma.lock so the project is ready for LPM dependency resolution.

## First page

    function home(request)
        return page("Home", element("main", {class: "container"}, [
            element("h1", {}, ["Hello from LUMA!"]),
            element("p", {}, ["A real HTTP server, powered by LUMA."])
        ]))
    end

    route("/", home)
    style(".container", {maxWidth: "48rem", margin: "4rem auto", padding: "2rem"})

A route handler receives one request object. It returns a Page, a Response, an element tree, or (for API routes) a JSON-compatible value.

## Commands

- luma web init NAME creates a project without overwriting an existing directory.
- luma web dev starts the local development server and polls for entry-file changes.
- luma web build validates routes and writes a deployable dist/ directory.
- luma web start serves dist/ when present, otherwise the project root.
- --host, --port, and --entry customize server settings.
