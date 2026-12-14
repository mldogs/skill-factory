# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=11.2.1,<13"]
# ///
"""Render a trusted local scene to a contact sheet or an independently verified MP4."""

import argparse
import json
import math
import os
import runpy
import shutil
import subprocess as sp
import tempfile
import tomllib
import wave
from array import array
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from sys import byteorder

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit("Install Pillow or use uv run render.py --help.") from None


@dataclass(frozen=True)
class Video:
    width: int
    height: int
    fps: int
    frames: int

    @property
    def seconds(self):
        return self.frames / self.fps

    @classmethod
    def from_config(cls, settings, scale, fps):
        w, h = settings["width"], settings["height"]
        fps = settings["fps"] if fps is None else fps
        duration = settings["duration"]
        if not all(type(n) is int and n > 0 for n in (w, h, fps, scale)):
            raise ValueError("Width, height, fps and scale must be positive integers.")
        if w * scale % 2 or h * scale % 2:
            raise ValueError("H.264 yuv420p requires even output dimensions.")
        if type(duration) not in (float, int) or not math.isfinite(duration):
            raise ValueError("Duration must be a finite number in seconds.")
        frames = round(fps * duration)
        if frames < 1:
            raise ValueError("The duration must cover at least one frame.")
        return cls(w * scale, h * scale, fps, frames)


@lru_cache(maxsize=256)
def _font(candidates, pixels):
    for name in candidates:
        try:
            return ImageFont.truetype(name, pixels)
        except OSError:
            continue
    raise ValueError(
        "No usable font. Set fonts in scene.toml to a local TrueType or OpenType file."
    )


class Canvas:
    """Logical coordinates stay fixed when the export scale changes."""

    def __init__(self, video, scale, background, fonts):
        self.image = Image.new("RGB", (video.width, video.height), background)
        self.draw = ImageDraw.Draw(self.image)
        self.scale = scale
        self.fonts = fonts

    def line(self, x, y, u, v, color, width):
        k = self.scale
        self.draw.line((x * k, y * k, u * k, v * k), color, max(1, round(width * k)))

    def dot(self, x, y, radius, color):
        k = self.scale
        self.draw.ellipse(
            ((x - radius) * k, (y - radius) * k, (x + radius) * k, (y + radius) * k), fill=color
        )

    def box(self, x, y, width, height, color, radius=0):
        k = self.scale
        bounds = (
            (x - width / 2) * k,
            (y - height / 2) * k,
            (x + width / 2) * k,
            (y + height / 2) * k,
        )
        self.draw.rounded_rectangle(bounds, radius * k, fill=color)

    def text(self, x, y, text, size, color, limit=None):
        k = self.scale
        text = str(text)
        font = _font(self.fonts, round(size * k))
        if limit is not None and font.getlength(text) > limit * k:
            pixels = math.floor(size * k * limit * k / font.getlength(text))
            if pixels < 1:
                raise ValueError(f"Label is too wide: {text!r}")
            font = _font(self.fonts, pixels)
        self.draw.text((x * k, y * k), text, anchor="mm", fill=color, font=font)


def load_scene(folder, video, scale, config):
    # scene.py is user-authored Python. Only open a project whose code you trust.
    draw = runpy.run_path(str(folder / "scene.py")).get("draw")
    if not callable(draw):
        raise ValueError("scene.py must define draw(canvas, seconds, config).")
    fonts = config.get("fonts", [])
    if not isinstance(fonts, list) or any(not isinstance(f, str) for f in fonts):
        raise ValueError("fonts must be a list of font filenames.")
    names = tuple(str(folder / f) if (folder / f).is_file() else f for f in fonts)
    background = config["background"]
    if not isinstance(background, str):
        raise ValueError("background must be a Pillow color string.")

    def frame(index):
        canvas = Canvas(video, scale, background, names)
        draw(canvas, index / video.fps, config)
        if canvas.image.mode != "RGB" or canvas.image.size != (video.width, video.height):
            raise ValueError(f"Frame {index} changed image mode or dimensions.")
        return canvas.image

    return frame


def sheet(frame, video, target, cols, rows, width):
    """Sample real frame indices, including the very first and last frame."""
    if min(cols, rows, width) < 1:
        raise ValueError("Sheet dimensions must be positive.")
    height = max(1, round(width * video.height / video.width))
    grid = Image.new("RGB", (width * cols, height * rows))
    for i in range(cols * rows):
        index = round(i * (video.frames - 1) / max(1, cols * rows - 1))
        thumb = frame(index).resize((width, height), Image.Resampling.LANCZOS)
        grid.paste(thumb, (i % cols * width, i // cols * height))
    grid.save(target, format="PNG")


def synthesize(path, seconds, notes, rate):
    """Make short, click-free reference cues from [time, frequency, duration, gain]."""
    if type(rate) is not int or rate <= 0:
        raise ValueError("audio.rate must be a positive integer.")
    samples = array("h", [0]) * round(seconds * rate)
    for cue in notes:
        if (
            not isinstance(cue, list)
            or len(cue) != 4
            or not all(type(n) in (float, int) and math.isfinite(n) for n in cue)
        ):
            raise ValueError("Each cue needs four finite numbers: time, pitch, length, gain.")
        start, freq, duration, gain = cue
        if not (0 <= start < seconds and 0 < freq < rate / 2 and duration > 0 and 0 <= gain <= 1):
            raise ValueError(f"Invalid cue at {start} s. Check time, pitch, length and gain.")
        offset = round(start * rate)
        count = min(len(samples) - offset, round(duration * rate))
        if count < 2:
            raise ValueError("Cue is shorter than two samples.")
        for n in range(count):
            phase = n / (count - 1)
            envelope = math.sin(math.pi * phase) ** 2
            tone = math.sin(math.tau * freq * n / rate)
            sample = samples[offset + n] + round(32767 * gain * tone * envelope)
            samples[offset + n] = max(-32768, min(32767, sample))
    if byteorder == "big":
        samples.byteswap()
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, samples.itemsize, rate, 0, "NONE", "NONE"))
        wav.writeframes(samples.tobytes())


def soundtrack(folder, tmp, video, audio):
    if audio is None:
        return None
    if not isinstance(audio, dict):
        raise ValueError("Expected an [audio] table.")
    if ("file" in audio) == ("cues" in audio):
        raise ValueError("Choose one audio source: file or cues.")
    if "file" in audio:
        if not isinstance(audio["file"], str):
            raise ValueError("audio.file must be a filename.")
        track = folder / audio["file"]
        if not track.is_file():
            raise ValueError(f"Audio file missing: {track}")
        return track
    if not isinstance(audio["cues"], list):
        raise ValueError("audio.cues must be a list.")
    if not audio["cues"]:
        return None
    track = tmp / "cues.wav"
    synthesize(track, video.seconds, audio["cues"], audio["rate"])
    return track


def encode(frame, video, audio, output, crf):
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s:v",
        f"{video.width}x{video.height}",
        "-r",
        str(video.fps),
        "-i",
        "pipe:0",
    ]
    if audio:
        command += [
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            "apad",
            "-t",
            f"{video.seconds:.9f}",
            "-c:a",
            "aac",
        ]
    command += [
        "-c:v",
        "libx264",
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with sp.Popen(command, stdin=sp.PIPE) as process:
        with process.stdin as stream:
            for index in range(video.frames):
                stream.write(frame(index).tobytes())
        if process.wait():
            raise ValueError("FFmpeg could not finish encoding.")


def verify(path, video, with_audio):
    result = sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    streams = json.loads(result)["streams"]
    movies = [s for s in streams if s["codec_type"] == "video"]
    if len(movies) != 1:
        raise ValueError("Expected one video stream.")
    movie = movies[0]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    if (movie["width"], movie["height"], int(movie["nb_frames"])) != (
        video.width,
        video.height,
        video.frames,
    ) or movie["codec_name"] != "h264":
        raise ValueError("Unexpected video format, size or frame count.")
    if Fraction(movie["avg_frame_rate"]) != video.fps:
        raise ValueError("Unexpected frame rate.")
    if abs(float(movie["duration"]) - video.seconds) > 0.5 / video.fps:
        raise ValueError("Unexpected video duration.")
    if len(audio) != int(with_audio) or (audio and audio[0]["codec_name"] != "aac"):
        raise ValueError("Unexpected audio stream.")
    if audio:
        # Allow one encoded AAC frame at the stream boundary.
        tolerance = 1024 / int(audio[0]["sample_rate"])
        if abs(float(audio[0]["duration"]) - video.seconds) > tolerance:
            raise ValueError("Unexpected audio duration.")
    sp.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-f", "null", "-"], check=True)


def publish(path, build):
    """Keep unfinished files private and never replace a concurrent export."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        tmp = Path(stage) / path.name
        build(tmp)
        try:
            os.link(tmp, path)
        except FileExistsError:
            raise
        except OSError:
            # Some removable drives and shared volumes do not support hard links.
            with tmp.open("rb") as src, path.open("xb") as dest:
                try:
                    shutil.copyfileobj(src, dest)
                    dest.flush()
                except OSError:
                    dest.close()
                    path.unlink(missing_ok=True)
                    raise


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument("project", type=Path, help="trusted folder with scene.toml and scene.py")
    parser.add_argument("--out", type=Path, help="new MP4 file")
    parser.add_argument("--sheet", type=Path, help="new PNG contact sheet")
    parser.add_argument("--columns", type=int, default=4, help="sheet columns")
    parser.add_argument("--rows", type=int, default=3, help="sheet rows")
    parser.add_argument("--thumb-width", type=int, default=240, help="preview width in pixels")
    parser.add_argument("--fps", type=int, help="override the project frame rate")
    parser.add_argument("--scale", type=int, default=1, help="integer export multiplier")
    parser.add_argument("--crf", type=int, default=18, help="H.264 constant rate factor (0–51)")
    parser.add_argument("--silent", action="store_true", help="skip the audio source")
    args = parser.parse_args()
    if not (args.out or args.sheet):
        parser.error("Specify --out or --sheet.")
    for path, suffix in [(args.out, ".mp4"), (args.sheet, ".png")]:
        if path and (path.suffix.lower() != suffix or path.exists() or path.is_symlink()):
            parser.error(f"Choose an unused {suffix} filename: {path}")
    if args.out:
        if not 0 <= args.crf <= 51:
            parser.error("Expected --crf between 0 and 51.")
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool):
                parser.error(f"MP4 export requires {tool} on PATH.")
    folder = args.project.resolve()
    with (folder / "scene.toml").open("rb") as file:
        config = tomllib.load(file)
    if not isinstance(config["video"], dict):
        parser.error("Expected a [video] table in scene.toml.")
    video = Video.from_config(config["video"], args.scale, args.fps)
    config["video"]["fps"] = video.fps
    frame = load_scene(folder, video, args.scale, config)
    if args.sheet:
        publish(
            args.sheet,
            lambda path: sheet(frame, video, path, args.columns, args.rows, args.thumb_width),
        )
        print(f"Sheet: {args.sheet}")
    if args.out:

        def render(path):
            source = None if args.silent else config.get("audio")
            audio = soundtrack(folder, path.parent, video, source)
            encode(frame, video, audio, path, args.crf)
            verify(path, video, audio is not None)

        publish(args.out, render)
        print(
            f"Verified: {args.out} ({video.width}×{video.height}, "
            f"{video.frames} frames, {video.seconds:g} s)"
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, sp.CalledProcessError) as exc:
        raise SystemExit(f"Render error: {exc}") from None
    except KeyError as exc:
        raise SystemExit(f"Missing field: {exc}") from None
