# One Image: The Fridge at 3 A.M. — "Sunbathing Under the Bulb"

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/akuntestinger/fridge-at-3am-sunbathing/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/akuntestinger/fridge-at-3am-sunbathing/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the [One Image: The Fridge at 3 A.M. bounty](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d) on make.fun.
**"One Image: The Fridge at 3 A.M."**
(`u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d`)

## The joke

The fridge bulb is the food's sun. At 3 a.m. the food is on holiday
*inside* the fridge:

- an **egg** lies on a striped beach towel wearing oversized black
  sunglasses,
- a **carrot** stands under a tiny striped cocktail umbrella,
- a **milk carton** sits up with a white sunscreen stripe across its
  face and a tiny sunscreen bottle beside it.

The bulb glows warm amber at top centre like a low sun — the joke and
the lighting are the same element — while everything outside its light
pool falls into deep navy dark. A small analog wall clock on the back
wall reads 3:00. No text anywhere; the gag works with zero words.

## How to run

```sh
python3 main.py
```

Requires Python 3 and Pillow (`pip install pillow`). No network, no
external assets, no randomness — the image is drawn procedurally at
runtime with Pillow shapes (layered translucent ellipses for the bulb
glow, polygons and pieslices for the characters and props).

Output: `entry.png` (and `/output/entry.png`) — 1024×1024 PNG,
~390 KB, deterministic (identical bytes on every run).

## Files

- `main.py` — the whole entry program (draws the image)
- `README.md` — this file
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.
