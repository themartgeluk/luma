# Component reference

The current Tk renderer maps these LUMA constructors to actual Tk/ttk widgets.

## Content and controls

- `label(value[, options])`: text display. The existing LUMA `text(value)` conversion builtin remains unchanged.
- `heading(value[, options])`: emphasized label; accepts `size`.
- `icon(name[, options])`: displays a text glyph or emoji.
- `image(relative_path[, options])`: loads a project-local PNG/GIF/PPM/PGM asset.
- `button(label, handler[, args][, options])`: invokes a LUMA function. `shortcut` may be a Tk key sequence such as `<Control-s>`.
- `text_input(state[, options])` and `password_input(state[, options])`: editable fields bound to State.
- `checkbox(state, {label: ...})`, `slider(state, {min: ..., max: ...})`, `radio_group(state, options)`, and `dropdown(state, options)`.

## Layout

- `column(children[, options])`, `row(children[, options])`, `container(children[, options])`.
- `card(children[, options])`, `scroll(children[, options])`, `spacer({width: ..., height: ...})`.
- `tabs(children[, options])`: each child can provide a `title` property.
- `navbar(children[, options])`: a horizontal navigation layout.
- `dialog(children[, {title: ...}])`: opens a modal top-level dialog.

## Data and feedback

- `list_view(state, render_function[, options])`: rebuilds only its list region when the data State changes. An optional `filter` State supports `all`, `active` and `completed` filters for objects with a `done` field.
- `table(rows[, options])`: creates a read-only table from a list of objects or rows.
- `progress(value[, {max: ...}])`: displays a progress bar.

## Application menu

Assign a `menu([...])` component to the window options' `menu` property. Its children are `menu_item(label, handler[, args])` components. Menu callbacks are ordinary LUMA functions.

Common layout properties include `padding`, `gap`, `width`, `height`, `fill`, `expand`, `align` and `wrap`. Window properties include `title`, `width`, `height`, `min_width`, `min_height`, `icon` and `menu`.

Known limits: table rows and progress values are static after creation; there is no data-grid editing API. Tabs are simple tab containers. Navbar is a horizontal layout rather than a platform-specific navigation controller. Image formats depend on Tk's built-in PhotoImage support. The renderer currently supports one main application window.
