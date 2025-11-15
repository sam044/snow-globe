# snow-globe

A snow globe that draws itself, in ASCII, in a pygame window.

![demo](demo.gif)

It isn't a 3D engine — it's a pile of points with normals, sorted by the order
they appear, shaded against one fixed light and dropped into a character grid at
30fps. The glass is the only thing raymarched: one ray per cell against a sphere,
so the rim and the fresnel edge come out right without a mesh.

The timeline builds the stand, then the glass, then pours the snow, then raises
the cabin log by log, and shakes it every sixteen seconds once it's done. Nothing
is animated that isn't in the build order, so what's on screen is always a prefix
of the point array.

## run

    pip install -r requirements.txt
    python snow_globe.py

Python 3.10+. Frame time is clamped to 1/15s so a stall doesn't teleport the
timeline.

## controls

    space   pause
    r       restart
    s       screenshot to the working directory
    esc     quit