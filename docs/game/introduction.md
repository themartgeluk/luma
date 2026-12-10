# LUMA Engine

LUMA Engine is the 2D game framework shipped with LUMA 0.9. It runs LUMA game logic through the existing interpreter and draws through a replaceable backend interface. The first interactive backend is a desktop Tk Canvas renderer; tests use MockBackend.

## Quick start

```bash
pip install -e .
luma game init my-game
cd my-game
luma game dev
```

A game entry point configures a window, creates a scene and sprites, then passes an ordinary LUMA function to `run_game(update)`. The callback receives frame delta seconds. Use `key_down("right")` and `sprite.move(dx, dy)` to respond to input.

## Current scope

The initial release provides a 2D object/scene model, delta-time update loop, keyboard and mouse button state, camera offsets, rectangle/circle overlap queries, simple velocity/acceleration/gravity integration, and cached raster images. It does not yet provide collision resolution, audio playback, gamepad support, a sprite-sheet renderer, a game editor, or mobile backends.
