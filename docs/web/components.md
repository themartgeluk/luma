# Components

Components are ordinary LUMA functions that return an Element tree. There is no separate component declaration keyword in 0.5.0; functions are the component abstraction.

    function Badge(label, tone)
        return element("span", {class: "badge badge-{tone}"}, [label])
    end

    function ProfileCard(person)
        return element("article", {class: "profile"}, [
            element("h2", {}, [person.name]),
            Badge(person.role, "accent")
        ])
    end

    function home(request)
        return page("Profiles", ProfileCard({name: "Riley", role: "Designer"}))
    end

    route("/", home)

A component can accept any LUMA value, call other components, use imports, build conditional branches and generate repeated children with while loops. Component reuse is server-side: the function runs in the server interpreter and the returned tree is rendered to HTML.

Styles are currently global. Use a component-specific class naming convention (for example, profile-card__title) to avoid collisions. Scoped CSS compilation and browser hydration are not included yet.
