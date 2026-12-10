# Rendering and assets

The Tk Canvas backend draws visible sprites in ascending layer order. Colored sprites are rectangles. PNG and GIF images are loaded lazily and cached by resolved path for the lifetime of the renderer. Camera coordinates are subtracted from world coordinates. Canvas dimensions come from game width and height.

The current renderer does not yet implement texture scaling/rotation/alpha blending, sprite-sheet frame selection, font rendering, resolution scaling, batching, or GPU acceleration. Rotation is stored as object state but not drawn. Tk Canvas is a pragmatic first desktop backend, not a high-performance renderer.

Asset layout:

- `assets/images/`: PNG/GIF sprites and backgrounds.
- `assets/audio/`: reserved for a future audio backend; not played in 0.9.
- `assets/fonts/`: reserved for future font rendering.
- `scenes/`: optional LUMA source modules for scene logic.

Missing image files and invalid paths raise clear runtime errors. Avoid absolute asset paths.
