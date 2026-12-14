# Motion Storyteller

**English** · [Русский](README.ru.md) · [Install](../../README.md#install) · [Skill](../../video/motion-storyteller/SKILL.md)

**Cinematic stick-figure animation and animated infographics.** The first film tells a story through posture, light and a change of viewpoint. The other two use motion alone to explain a comparison and a chain reaction. All three use the same [2D renderer](../../video/motion-storyteller/scripts/render.py).

| Perspective · 8 s | Prediction · 18 s | Cause and effect · 13 s |
| :---: | :---: | :---: |
| ![A turn reveals a second worker holding the beam.](perspective/preview.gif) | ![Two dots race. The faster one pauses.](race/preview.gif) | ![A signal stops at a gap. One link restores the path.](chain/preview.gif) |
| [The beam](perspective/) | [The race](race/) | [The chain](chain/) |

## Tell your own story

> $motion-storyteller Show why the longer checkout line sometimes moves faster. Let me choose a line before the reveal. Use a 30-second vertical film without narration. Show me the script first.

In Claude Code, use `/motion-storyteller`. The agent creates a new scene for each brief. Give it the path to a specific example if you want a variation. Only the skill folder is required for installation.

## Render an example

From the repository root, use `uv`, `ffmpeg` with libx264 and AAC, and `ffprobe`. Pick a font with the glyphs you need. If none of the fonts in `scene.toml` are available, place your own TTF or OTF next to the scene and list it in `fonts`.

```sh
renderer=video/motion-storyteller/scripts/render.py
scene=examples/motion-storyteller/perspective

uv run "$renderer" "$scene" --sheet frames.png
uv run "$renderer" "$scene" --scale 2 --out beam.mp4
```

The first command creates a contact sheet. The second produces a 1080 × 1920 film with sound. Use a fresh filename for each run. Review any unfamiliar scene first because `scene.py` executes Python.

## Change one thing

Set `language = "ru"` in a copy of any example's `scene.toml` for Russian captions. For another language, add a matching labels table and choose a suitable font.

| Project | Edit the TOML | Watch what changes |
| --- | --- | --- |
| [The beam](perspective/scene.toml) | Move `turn_start` closer to `turn_end` | A longer pause delays the reveal and speeds up the turn. |
| [The race](race/scene.toml) | Reduce the first lane's `rest` from 3 to 1 | A wins in 5 seconds. The winner and time labels update together. |
| [The chain](chain/scene.toml) | Change `gap_after` from 5 to 8 | The signal travels farther before the break. |

Adjust `audio.cues` after timing changes or add `--silent`. Edit `scene.py` for new motion. See the [render guide](../../video/motion-storyteller/references/render.md) for all methods and options.

## Verify the renderer

```sh
uv run tests/motion-storyteller/test_render.py -v
```

The tests install a temporary copy, create a new scene and check real PNG and MP4 exports.
