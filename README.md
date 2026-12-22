# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=badge&utm_campaign=zalana28/corgi-ramen-entry)
[![rank](https://make.fun/badge/zalana28/corgi-ramen-entry/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=badge&utm_campaign=zalana28/corgi-ramen-entry)
[![reward](https://make.fun/badge/zalana28/corgi-ramen-entry/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=badge&utm_campaign=zalana28/corgi-ramen-entry)

Entry for the make.fun bounty
[Corgi Astronaut Slurping Ramen in Zero Gravity](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8):
one original square picture of a cheerful corgi in a tiny astronaut
spacesuit, floating in zero gravity beside a window overlooking Earth,
trying to eat instant ramen noodles with chopsticks.

The gag: the noodles have escaped the cup and looped around the helmet,
and the strand the corgi is slurping is stuck to the *outside* of the
glass bubble while its tongue reaches for it from inside. Escaped broth
droplets, a runaway narutomaki and green-onion rings drift around the
cabin; Earth fills the big round window behind.

![entry](entry.png)

## How to run

```sh
python3 main.py
```

Stdlib only — no dependencies. The program renders the scene
procedurally at 2x with its own scanline rasterizer, box-downsamples to
1024x1024, and writes a deterministic PNG to `/output/entry.png`
(falling back to `./entry.png` when `/output` is not writable).
Re-runs are byte-identical.

## License

MIT — see [LICENSE](LICENSE).
