# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

![make.fun competition](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)
![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/reward.svg)

Entry for the [make.fun competition](https://make.fun/competitions/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
"Loaf Achieved: A Flour-Dusted Robot's First Sourdough".

`main.py` is a pure-stdlib procedural renderer: a small scanline
rasterizer (ellipses, polygons, soft radial stamps for flour clumps and
glows, smooth value-noise for plaster and crust) paints the scene into
an RGB buffer, a final pass adds painterly grain, vignette and warm
light falloff, and a hand-rolled zlib/struct PNG encoder writes the
1024x1024 image. No PIL, no numpy, no embedded assets -- the grading
sandbox only needs Python itself. The picture: a tiny earnest kitchen
robot, apron and face dusted in clumpy flour (handprints included),
one glowing eye squinting with pride, both arms hoisting a hilariously
lopsided sourdough -- risen dome on the left, collapsed right side
drooping off the board -- in a warm morning bakery kitchen.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

It writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
No dependencies beyond the Python standard library. MIT licensed.
