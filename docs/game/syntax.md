# Game syntax and API

No new grammar productions were added. Game projects use ordinary LUMA declarations, functions, object literals and calls, so existing parser and tooling behavior remains unchanged.

```luma
game({title: "Demo", width: 960, height: 540, background: "#18202b"})
let main = scene("Main")
let player = sprite(nil, {x: 120, y: 200, width: 36, height: 36, color: "#e87932"})
function update(delta)
    if key_down("right")
        player.move(200 * delta, 0)
    end
end
run_game(update)
```

- `game(options)`: set title, width, height, background and target fps.
- `scene(name)`: create a scene; the first scene becomes active.
- `sprite(path, options)`: create a sprite in the active scene. Use `nil` for a colored rectangle. Options include x, y, width, height, color, scale, rotation, layer and name.
- `sprite.move(dx, dy)`, `sprite.destroy()`: move or remove an object.
- `run_game(update, draw)`: start the event loop; callbacks receive delta seconds.
- `key_down(key)`, `mouse_down(button)`: query current input state.
- `switch_scene(name)`, `add_to_scene(object, scene)`: scene operations.
- `physics(sprite, options)`: attach a simple body. Options: velocity, acceleration, gravity, friction, mass, static.
- `collides(a, b, shape)`: overlap query; shape is rect (default) or circle.
- `camera_move(dx, dy)`: move the camera offset.
- `debug_draw(enabled)`: reserved diagnostic flag; visual overlays are not yet rendered.

Sprite coordinates are world-space centers, positive x points right and positive y points down. Image paths are relative to the project root and may not escape it.
