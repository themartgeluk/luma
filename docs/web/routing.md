# Routing

Declare a GET page route with route(path, handler). Declare other methods with api(path, method, handler); API handlers may also return a Page.

    function home(request)
        return page("Home", element("h1", {}, ["Home"]))
    end

    function user(request)
        let id = request.params.id
        return page("User", element("h1", {}, ["User {id}"]))
    end

    route("/", home)
    route("/users/{id}", user)

Supported methods are GET, POST, PUT, PATCH and DELETE. Dynamic path segments use {name}. Request objects expose method, path, params, query, headers, cookies, form and json. Query and form values are strings.

Unknown routes return 404. Duplicate method/path pairs and invalid route patterns fail during startup. Local redirects use redirect("/path"); external and protocol-relative redirects are rejected.
