"""Render a captioned demo from the checked-in output of a real model run."""
from pathlib import Path
import subprocess
import tempfile
import textwrap

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demo" / "repo-readiness-demo.mp4"
TEXT = (ROOT / "example-output.txt").read_text()
RAW, MODEL = TEXT.split("\nModel analysis:\n", 1)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def slide(title, lines, footer, destination):
    image = Image.new("RGB", (1280, 720), "#0b1220")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(FONT, 37)
    body_font = ImageFont.truetype(FONT, 22)
    foot_font = ImageFont.truetype(FONT, 19)
    draw.text((65, 48), title, font=title_font, fill="#8bd5ff")
    draw.rounded_rectangle((52, 115, 1228, 620), radius=18, fill="#172338")
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, width=76, break_long_words=False) or [""])
    if len(wrapped) > 15:
        raise ValueError(f"slide has {len(wrapped)} lines: {title}")
    y = 145
    for line in wrapped:
        draw.text((75, y), line, font=body_font, fill="#e7eef9")
        y += 30
    draw.text((65, 650), footer, font=foot_font, fill="#a7b9d1")
    image.save(destination)


def main():
    with tempfile.TemporaryDirectory() as temporary:
        temp = Path(temporary)
        scenes = [
            ("Repo Readiness Agent", [
                "Cortensor Hackathon #5 / OpenMinion 0.1 SDK", "",
                "One useful workflow: inspect four repo basics,",
                "then ask a real model to explain the gaps.", "",
                "This video displays a captured real model-backed run.",
            ], "Demo captured 30 Nov 2026 · 1 minute 30 seconds", 12),
            ("Run command and raw evidence", [
                "$ python agent.py examples/incomplete-repo --config config.real.json", "",
                *RAW.strip().splitlines()[:11],
            ], "Python tool checks file presence; it reads no source contents.", 25),
            ("Evidence, continued", [
                *RAW.strip().splitlines()[11:], "",
                "The example intentionally lacks license, tests, and CI.",
            ], "READY means four categories were found; NOT READY flags gaps.", 14),
            ("Model-backed analysis", [
                *MODEL.strip().replace("**", "").splitlines(), "",
                "The summary is advisory. The JSON is the source of truth.",
            ], "OpenMinion Agent + @tool + forced_tools; model: Otak-Rem-2", 23),
            ("What worked / limits", [
                "Working: required tool ran; model summarized missing files.",
                "Tested: README, LICENSE, tests, CI presence on two repos.", "",
                "Limits: tests and CI were not executed; layout detection",
                "is conventional. No SDK bug is claimed.", "",
                "Next: run tests in a sandbox; verify CI status.",
            ], "Source, setup, tests and feedback are in the project README.", 16),
        ]
        listing = []
        for number, (title, lines, footer, seconds) in enumerate(scenes):
            path = temp / f"scene-{number}.png"
            slide(title, lines, footer, path)
            listing.append(f"file '{path}'\nduration {seconds}\n")
        listing.append(f"file '{temp / 'scene-4.png'}'\nduration 0.083\n")
        playlist = temp / "slides.txt"
        playlist.write_text("".join(listing))
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(playlist), "-t", "90", "-vf", "fps=12,format=yuv420p", "-c:v", "libx264", "-crf", "23", "-movflags", "+faststart", str(OUTPUT)], check=True)
    print(OUTPUT)


if __name__ == "__main__":
    main()
