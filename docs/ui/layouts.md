# Layouts and styling

column and row use Tk's pack geometry manager. Layouts fill available space and can expand when the parent window is resized. container, card, scroll, navbar and tabs provide common composition patterns. Use padding and gap to create spacing.

The first release is responsive within a resizable desktop window; it does not yet include a breakpoint engine or a browser-style constraint/grid system. Use nested rows and columns and set sensible min_width/min_height on the window. Theme currently follows Tk's platform theme; the window theme property is reserved and does not yet implement a custom design-token system.
