# Component reference

The current Tk renderer includes these constructors:

- Content: label(value[, options]), heading(value[, options]), icon(name[, options]), image(relative_path[, options]).
- Actions and input: button(label, handler[, args][, options]), menu_item(label, handler[, args]), text_input(state[, options]), password_input(state[, options]), checkbox(state, {label: ...}), slider(state, {min: ..., max: ...}), radio_group(state, options), dropdown(state, options).
- Layout: column(children[, options]), row(children[, options]), container(children[, options]), card(children[, options]), scroll(children[, options]), spacer({width: ..., height: ...}).
- Menus and navigation: menu([menu_item(...), ...]) may be assigned to the window menu property; tabs, navbar and dialog provide navigation/layout structures.\n- Data and navigation: list_view(state, render_function[, options]), table(rows[, options]), tabs(children[, options]), navbar(children[, options]), dialog(children[, options]).
- Feedback: progress(value[, options]).

Properties used by the renderer include size, padding, gap, width, height, min_width, min_height, fill, expand, align, wrap, min, max and shortcut. Tk's themed widgets provide the native platform appearance. Image support depends on Tk's built-in PhotoImage formats (PNG/GIF/PPM/PGM).

Current limitations: table rows are static at creation; progress bars are static; tabs use each child component's title property; dialog and navbar are layout containers rather than a complete native navigation/modal system. A dedicated menu bar is not yet exposed. Unsupported properties are ignored by Tk rather than interpreted as arbitrary code.
