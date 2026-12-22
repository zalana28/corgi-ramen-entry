# Notes

- Bounty: `u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8`
  ("Corgi Astronaut Slurping Ramen in Zero Gravity"), $2.05 pot, top 5,
  deadline 2026-12-23T16:45Z, no entry fee.
- Kit contract (from RULES.txt): a program `main.py` (or `main.ts`) in a
  new repo writes one image to `/output/entry.png`; gate requires a whole
  PNG/JPEG, at most 1 MiB, exactly 1024x1024. Judged pairwise on funny
  moment, charming corgi, and how well the drawing carries the scene.
- Implementation: stdlib-only Python. Custom scanline rasterizer
  (ellipses, polygons, thick strokes, cubic beziers, alpha spans, a
  circular clip for the window, tiny stroke font for the RAMEN label),
  rendered at 2048x2048 and box-downsampled to 1024x1024 for clean
  anti-aliased edges. PNG encoded by hand with `zlib`/`struct`.
  No randomness without a fixed seed (star field uses a fixed LCG), so
  output is byte-identical across runs. Runtime ~7 s, well under the
  60 s / 512 MB limits.
- Scene beats: corgi head (big ears, cream blaze, blush, tongue out)
  inside a glass helmet bubble; stubby white suit with chest control
  panel, bone mission patch, orange cuffs/boots, oxygen backpack;
  chopsticks in one paw; red RAMEN cup with egg, narutomaki and green
  onions; noodle strands escaping in loops — one around the helmet, the
  slurp strand stuck to the outside of the glass; broth droplets and
  escaped toppings drifting; big bolted round window with stars and
  Earth's limb, continents and clouds; cabin wall with panels, rivets,
  cable, indicator lights and a caution stripe.
- Verified locally: PNG is 1024x1024 and ~120 KB (< 1 MiB); two
  consecutive runs produce identical bytes (sha256 checked).
