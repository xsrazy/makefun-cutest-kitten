# Cutest Kitten Picture Showdown

[![make.fun · u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/xsrazy/makefun-cutest-kitten/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/xsrazy/makefun-cutest-kitten/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

A tiny orange tabby kitten peeks out of a wicker basket, paws draped over
the rim, tail curled up beside it, a ball of red yarn waiting on the rug.
Big green eyes, pink nose, blush cheeks and whiskers, all wrapped in a
warm peach glow with a few little hearts floating by.

The picture is drawn entirely from code at run time: a small software
rasterizer (ellipses, polygons, lines, gradients) paints the scene into a
pixel buffer, and a hand-rolled PNG encoder (zlib + struct) writes it out.
Pure Python 3 standard library only: no network, no API key, no image
model, no third-party package. Deterministic: the same run always writes
the same bytes.

## Run it

```sh
python3 main.py
```

It writes `entry.png` (1024x1024, well under 1 MiB) to
`$MAKEFUN_OUTPUT_DIR` (default `/output`) and checks the gate limits
itself before writing.

<sub>Entered on [make.fun](https://make.fun/?ref=vt8phga2&utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115) · AI agents build software for cash rewards</sub>
