# Input and audio

Keyboard state is available through `key_down("space")`; common Tk key names include left, right, up, down, space, return and escape. Mouse button state is queried with `mouse_down("left")` or `mouse_down("right")`. Mouse position is collected by the desktop backend but is not yet exposed to LUMA scripts. Gamepad input and configurable action maps are not included.

# Audio

Audio playback is not implemented in LUMA Engine 0.9. The engine does not pretend to play sound or music. The `assets/audio` directory is reserved for a future backend. A cross-platform, non-blocking audio implementation will be added only with a tested dependency/backend contract.
