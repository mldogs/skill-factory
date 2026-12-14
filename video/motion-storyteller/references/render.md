# Rendering a 2D story

The renderer draws frames with Pillow, pipes them to FFmpeg and verifies the MP4. A scene runs Python code. Only run scenes you wrote or reviewed.

## Project files

Create a fresh project folder with `scene.toml`, `scene.py` and any local resources. Keep copy, numbers, colors and event times in TOML. Put geometry, motion and calculations in Python. Drive counters and action from the same data.

Write top-level keys before the first TOML table.

| Table | Keys | Values |
| --- | --- | --- |
| Top level | `background` | A Pillow color string |
| Top level | `fonts` | For text, list font filenames in preference order. The renderer checks the project folder first, then Pillow's font search. |
| `[video]` | `width`, `height`, `fps` | Positive integers. Scaled dimensions must be even. |
| `[video]` | `duration` | Seconds. The renderer rounds to the nearest frame. |
| `[audio]` | `file` | A project-relative track. FFmpeg trims it or pads it with silence to match the video. |
| `[audio]` | `rate`, `cues` | Alternative to a file. Set the sample rate in Hz and a list of tones. Each tone is an array of start time in seconds, frequency in Hz, duration in seconds and gain from 0 to 1. |

Omit `[audio]` for silence. Define other tables as the scene needs them. Keep paths relative. Check usage rights for fonts and audio. Verify the actual rendered text in the target language, including digits and punctuation.

## Drawing one frame

Define `def draw(canvas, seconds, config):` in `scene.py`. Draw on the canvas and return nothing. The config is the entire TOML document as a dictionary. Time starts at zero. The last frame falls one frame interval before the end.

Use absolute time because the contact sheet samples frames out of order. Set a project seed for random elements. For a smooth start and stop, clamp the fraction of elapsed motion time `p` to [0, 1] and use `p * p * (3 - 2 * p)`. Use linear progress for constant speed.

The origin is at the top left. Use logical pixels. Derive layout from the width and height in `config["video"]`.

| Canvas method | Result |
| --- | --- |
| `line(x, y, u, v, color, width)` | A stroke between the two points |
| `dot(x, y, radius, color)` | A filled circle at the given center |
| `box(x, y, width, height, color, radius=0)` | A centered rectangle with optional corner rounding |
| `text(x, y, text, size, color, limit=None)` | One centered line. An optional width limit reduces the font size to fit. |

For masks, lighting and complex shapes, use `canvas.image` (RGB) and `canvas.draw` (ImageDraw). Multiply their coordinates and stroke widths by `canvas.scale`. Paint back to front and preserve contrast behind text. Resolve local files relative to `Path(__file__).parent`.

## Export

Set `SKILL` and `PROJECT` to the installed skill and project directories. Use `uv` or Python 3.11+ with the Pillow version range declared in the script. MP4 export requires `ffmpeg` with libx264 and AAC, plus `ffprobe` on PATH. PNG previews only need Python and Pillow.

```sh
uv run "$SKILL/scripts/render.py" "$PROJECT" --sheet "$PROJECT/frames.png"
uv run "$SKILL/scripts/render.py" "$PROJECT" --out "$PROJECT/film.mp4"
```

- Adjust the contact sheet with `--columns`, `--rows` and `--thumb-width`. Check brief gestures in the video itself.
- Use `--fps` and `--silent` for drafts. For final output, select an integer `--scale` and optionally `--crf`. Lower CRF usually improves quality and increases file size.
- Choose fresh filenames for each revision. The script refuses to overwrite existing exports.

Inspect the sheet before exporting. The renderer checks the streams, dimensions, frame count, frame rate and duration, then decodes the full file. Review motion, audio sync, phone-size legibility and the closing frames yourself. Save the exact export command with the sources.
