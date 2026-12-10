# Objects and scenes

A Sprite stores image path, center position, dimensions, color, scale, rotation, visibility, layer, optional radius, trigger flag, name and optional Body. Objects can be added to scenes and destroyed. Scene has an object list, pause flag and loaded marker; switching scenes changes the active scene. Scene transitions, automatic loading/unloading hooks and component attachment APIs are not implemented yet.

# Physics and collisions

Bodies integrate acceleration and gravity into velocity, then velocity into position using seconds-based delta time. Friction applies a simple linear drag factor. Static bodies do not integrate. This is intentionally a small foundation, not a rigid-body solver: there is no collision response, restitution, joints, continuous collision detection or broad-phase spatial index.

`collides(a,b)` performs axis-aligned rectangle overlap. `collides(a,b,"circle")` uses circle radii (or half the smaller sprite dimension). These are overlap tests only; games decide how to respond.
