# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![Deny Everything: The Golden Retriever Sofa Cushion Contest](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![Rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/tranquilnaturevista-code/golden-sofa/rank.svg)](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![Reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/tranquilnaturevista-code/golden-sofa/reward.svg)](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

Entry for the [make.fun bounty "Deny Everything: The Golden Retriever Sofa
Cushion Contest"](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
($2, 10 paid places, free to enter).

One editorial cartoon, drawn entirely by code: a golden retriever planted
proudly in the middle of a sofa cushion that has well and truly exploded —
white fluff everywhere, torn seam flaps peeling away either side of him, the
deflated cushion skin dumped on the rug, a puff of stuffing on his head and
another at the corner of his mouth — wearing the unshakeable calm of a dog
who is certain nothing happened. The caption pleads his case:
*"It was like this, honest."*

## How it works

`main.py` is pure Python standard library — no Pillow, no dependencies — so
it runs anywhere Python 3 does:

- A small scanline rasterizer (filled ellipses, polygons, rounded rects,
  thick polylines/arcs) renders the scene at 2x supersampling, then
  box-downsamples to exactly 1024x1024 for clean cartoon edges.
- Fluff puffs are unions of circles with an inked silhouette; the caption is
  drawn with a hand-built stroke font.
- A hand-written PNG encoder (zlib + CRC chunks) writes `/output/entry.png`.
- Fully deterministic: the only randomness (scattered fluff bits) uses a
  fixed seed, so every run produces byte-identical output (~57 KB, ~1.5 s).

## Run

```sh
python3 main.py   # writes /output/entry.png
```

Set `ENTRY_OUT` to write somewhere else for local preview.
