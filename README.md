# Astral Age Sprint: One Minute of Star Magic

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/mixia666/astral-age-sprint-one-minute/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/mixia666/astral-age-sprint-one-minute/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

One minute of star magic: a 45-second vertical pilot for an 80s New Age
space magic fantasy series, made for the
[make.fun bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

A hooded traveller crosses a nebula sky — past a ringed planet, a chrome
pyramid under a synthwave sun, a turning ring of glowing runes, a
swirling portal, a chrome obelisk and a temple city in the clouds —
and returns at the end to face the radiant star gate.

## Files

- `video.mp4` — the pilot: 720×1280, 24 fps, 45 s, H.264 + AAC.
- `keyframes.jpg` — the 8-still sheet (1004×886) the judge sees, made
  from `video.mp4` with the exact commands in the competition kit.
- `generate_video.py` — the program that made the video: every frame
  is rendered procedurally with numpy + PIL (nebula skies, chrome
  geometry, glowing runes, the hooded traveller) and the synth-pad
  score is synthesised with numpy, then muxed with ffmpeg.
  Everything is original; no stock footage, music, images, real
  people or borrowed characters.
- `main.py` — the make.fun entrypoint: copies `keyframes.jpg` to
  `$MAKEFUN_OUTPUT_DIR/entry.png` and prints the path (stdlib only).

## Regenerate

```sh
python3 generate_video.py   # renders video.mp4 (needs ffmpeg, PIL, numpy)
```

## License

MIT — see `LICENSE`.
