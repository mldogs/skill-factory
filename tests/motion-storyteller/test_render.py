# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=11.2.1,<13"]
# ///
"""Black-box checks against an isolated copy of the skill. Requires FFmpeg and ffprobe."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from PIL import Image

SKILL = Path(__file__).resolve().parents[2] / "video" / "motion-storyteller"
SCENE = """
def draw(canvas, seconds, config):
    width = config["video"]["width"]
    canvas.dot(width * seconds, width/2, width/8, config["color"])
"""
CONFIG = """
background = "black"
color = "white"

[video]
width = 64
height = 64
fps = 8
duration = 1
"""
SOUND = """
[audio]
rate = 44100
cues = [[0.25, 220, 0.45, 0.25]]
"""


class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        installed = shutil.copytree(SKILL, self.root / "skills" / SKILL.name)
        self.script = installed / "scripts" / "render.py"
        self.project = self.root / "Новая сцена"
        self.project.mkdir()
        self.scene = self.project / "scene.py"
        self.scene.write_text(SCENE, encoding="utf-8")
        self.config = self.project / "scene.toml"
        self.config.write_text(CONFIG, encoding="utf-8")

    def render(self, *args, ok=True, env=None):
        process = subprocess.run(
            [sys.executable, self.script, self.project, *args],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(process.returncode == 0, ok, process.stdout + process.stderr)
        return process.stderr

    def streams(self, name):
        result = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", self.root / name]
        )
        return {s["codec_type"]: s for s in json.loads(result)["streams"]}

    def test_sheet_without_encoder_uses_first_and_last_frame(self):
        self.render(
            "--sheet",
            "check.png",
            "--columns",
            "2",
            "--rows",
            "1",
            "--thumb-width",
            "64",
            env={**os.environ, "PATH": ""},
        )
        with Image.open(self.root / "check.png") as sheet:
            self.assertEqual(sheet.size, (128, 64))
            self.assertEqual(sheet.getpixel((0, 32)), (255, 255, 255))
            self.assertEqual(sheet.getpixel((120, 32)), (255, 255, 255))
            self.assertEqual(sheet.getpixel((64, 32)), (0, 0, 0))

    def test_custom_fps_scale_and_no_audio(self):
        self.scene.write_text(SCENE + '\n    assert config["video"]["fps"] == 12\n')
        self.render("--out", "nested/v.mp4", "--scale", "2", "--fps", "12")
        streams = self.streams("nested/v.mp4")
        self.assertEqual(set(streams), {"video"})
        video = streams["video"]
        self.assertEqual((video["width"], video["height"], int(video["nb_frames"])), (128, 128, 12))

    def test_synthesized_sound_and_silent_override(self):
        self.config.write_text(CONFIG + SOUND)
        self.render("--out", "sound.mp4", "--sheet", "tiles.png")
        self.assertEqual(self.streams("sound.mp4")["audio"]["codec_name"], "aac")
        self.render("--out", "mute.mp4", "--silent")
        self.assertNotIn("audio", self.streams("mute.mp4"))

    def test_external_track_is_padded_or_trimmed(self):
        self.config.write_text(CONFIG + '\n[audio]\nfile = "звук.wav"\n', encoding="utf-8")
        for samples in (8000, 96000):
            with wave.open(str(self.project / "звук.wav"), "wb") as wav:
                wav.setparams((1, 2, 48000, 0, "NONE", "NONE"))
                wav.writeframes(bytes(samples * 2))
            name = f"audio-{samples}.mp4"
            self.render("--out", name)
            self.assertAlmostEqual(float(self.streams(name)["audio"]["duration"]), 1, delta=0.025)

    def test_protects_existing_files_before_running_scene(self):
        dest = self.root / "keep.mp4"
        dest.write_bytes(b"original")
        self.scene.write_text("raise RuntimeError('executed')")
        err = self.render("--sheet", "new.png", "--out", dest, ok=False)
        self.assertIn("unused", err)
        self.assertEqual(dest.read_bytes(), b"original")
        self.assertFalse((self.root / "new.png").exists())

    def test_bad_input_has_actionable_error(self):
        for config, expected in [
            (CONFIG.replace("width = 64", "width = 65"), "even"),
            (CONFIG.replace("duration = 1", "duration = nan"), "finite"),
            (CONFIG + SOUND.replace("0.45", "-1"), "cue"),
            (CONFIG + SOUND + 'file = "extra.wav"', "one audio source"),
            (CONFIG + '\n[audio]\nfile = "missing.wav"', "missing.wav"),
        ]:
            with self.subTest(expected=expected):
                self.config.write_text(config)
                self.assertIn(expected, self.render("--out", "fail.mp4", ok=False))
                self.assertFalse((self.root / "fail.mp4").exists())

    def test_failed_scene_does_not_leave_partial_video(self):
        self.scene.write_text(SCENE + "\n    if seconds > 0: raise ValueError('bad frame')\n")
        before = set(self.root.iterdir())
        self.assertIn("bad frame", self.render("--out", "broken.mp4", ok=False))
        self.assertEqual(set(self.root.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
