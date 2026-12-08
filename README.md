# snow-globe

A snow globe that builds itself in ASCII, in a pygame window, at 30fps.

![demo](demo.gif)

No mesh, no engine. Hundreds of thousands of points with normals, sorted by the
order they're created, shaded against one fixed light and dropped into a
character grid. Everything on screen is a prefix of that array, so the build
order *is* the animation.

The glass is the only surface actually intersected, one ray per cell against a
unit sphere at `c`:

$$\mathbf{p} = \mathbf{d}\left(\mathbf{d}\cdot\mathbf{c} - \sqrt{(\mathbf{d}\cdot\mathbf{c})^2 - |\mathbf{c}|^2 + R^2}\right)$$

The rim is where that disc goes negative. The bright edge is a stand-in for
Fresnel, linear in the grazing angle rather than Schlick's fifth power, because
a fifth power dies too fast to read at this resolution:

$$f = \mathrm{clamp}\left(\frac{0.34 - \cos\theta}{0.34}, 0, 1\right)$$

Points are spread with a Fibonacci sphere, `θ = π(3−√5)i`, which beats random
sampling for even coverage without a rejection loop. Shading is Blinn-Phong
against a fixed half-vector, exponent 8, 16 or 24 by material.

## run

    pip install -r requirements.txt
    python snow_globe.py

Python 3.10+. Frame time is clamped to 1/15s so a stall doesn't skip the
timeline.

## controls

    space   pause
    r       restart
    s       screenshot
    esc     quit

## license

MIT
