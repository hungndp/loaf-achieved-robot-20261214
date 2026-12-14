# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

![make.fun competition](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)
![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/hungndp/loaf-achieved-robot-20261214/reward.svg)

Entry for the [make.fun competition](https://make.fun/competitions/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
"Loaf Achieved: A Flour-Dusted Robot's First Sourdough".

The scene was drawn procedurally with PIL at 2x supersampling and
downscaled to a 1024x1024 PNG, embedded as base64 in `main.py` so the
entrypoint itself is stdlib-only (no PIL needed at grade time): a tiny
earnest kitchen robot, apron and face
dusted in flour (handprints included), one glowing eye squinting with pride,
both arms hoisting a hilariously lopsided sourdough whose right side sags
and droops off the board, in a warm morning bakery kitchen.

Run it with:

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

It writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
No dependencies beyond the Python standard library. MIT licensed.
