# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

![make.fun competition](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)
![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/reward.svg)

Entry for the [make.fun competition](https://make.fun/competitions/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
"Loaf Achieved: A Flour-Dusted Robot's First Sourdough".

`main.py` procedurally draws the scene with PIL at 2x supersampling and
downscales to a 1024x1024 PNG: a tiny earnest kitchen robot, apron and face
dusted in flour (handprints included), one glowing eye squinting with pride,
both arms hoisting a hilariously lopsided sourdough whose right side sags
and droops off the board, in a warm morning bakery kitchen.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

It writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
Only dependency: Pillow. MIT licensed.
