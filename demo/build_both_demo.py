"""Render a terminal replay of two captured real model runs."""
from pathlib import Path
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demo" / "repo-readiness-both.mp4"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
WIDTH, HEIGHT = 1280, 720
FPS = 10
TOP_Y = 62
FOOTER_Y = 676
LINE_HEIGHT = 19
WRAP_WIDTH = 98
MAX_LINES = (FOOTER_Y - 10 - TOP_Y) // LINE_HEIGHT


def load(name: str) -> str:
    return (ROOT / name).read_text().rstrip() + "\n"


def frame(lines: list[tuple[str, str]], footer: str) -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#0d1117")
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype(FONT, 22)
    body = ImageFont.truetype(FONT, 17)
    foot = ImageFont.truetype(FONT, 18)
    draw.rectangle((0, 0, WIDTH, 52), fill="#161b22")
    draw.text((28, 14), "repo-readiness  |  two captured real runs  |  Otak-Rem-2", font=title, fill="#8bd5ff")
    y = TOP_Y
    for text, color in lines[-MAX_LINES:]:
        draw.text((36, y), text, font=body, fill=color)
        y += LINE_HEIGHT
    draw.rectangle((0, FOOTER_Y, WIDTH, HEIGHT), fill="#161b22")
    draw.text((28, 688), footer[:110], font=foot, fill="#a7b9d1")
    return image


def color_for(line: str) -> str:
    if line.startswith("$"):
        return "#7ee787"
    if '"verdict": "NOT READY"' in line or line.strip() == "NOT READY":
        return "#ff7b72"
    if '"verdict": "READY"' in line or line.strip() == "READY":
        return "#3fb950"
    if line.startswith("#"):
        return "#a7b9d1"
    return "#e6edf3"


def main() -> None:
    not_ready = load("example-output.txt").splitlines()
    ready = load("example-output-ready.txt").splitlines()
    scenes: list[tuple[list[tuple[str, str]], str, float]] = []

    def add(lines: list[str], footer: str, seconds: float) -> None:
        wrapped: list[tuple[str, str]] = []
        for raw in lines:
            color = color_for(raw)
            for part in textwrap.wrap(raw, width=WRAP_WIDTH, break_long_words=False) or [""]:
                wrapped.append((part, color))
        scenes.append((wrapped, footer, seconds))

    intro = [
        "$ # Repo Readiness Agent — OpenMinion 0.1",
        "$ # Same checker, two example repositories.",
        "$ # READY means four file categories were found.",
        "$ # It does not mean tests or CI were executed.",
    ]
    add(intro, "Captured 30 Nov 2026. API key is not shown.", 6)

    first = ["$ python agent.py examples/incomplete-repo --config config.real.json", ""]
    add(first, "Run 1 of 2 — deliberately incomplete example", 2)
    shown = first[:]
    for line in not_ready:
        shown.append(line)
        add(shown, "Run 1 of 2 — incomplete-repo", 0.45)
    add(shown + ["", "# Verdict: NOT READY. README only."], "Run 1 of 2 — NOT READY is the correct result", 12)

    second = ["$ python agent.py examples/complete-repo --config config.real.json", ""]
    add(second, "Run 2 of 2 — example with README, license, tests, and CI", 2)
    shown = second[:]
    for line in ready:
        shown.append(line)
        add(shown, "Run 2 of 2 — complete-repo", 0.45)
    add(
        shown + ["", "# JSON verdict: READY. Summary is advisory.", "# Tests and CI were not executed."],
        "Run 2 of 2 — presence only, not a passing test suite",
        14,
    )
    add(
        [
            "$ # Both captured results",
            "$",
            "incomplete-repo   NOT READY   README only",
            "complete-repo     READY       README, LICENSE, tests, CI",
            "",
            "# Source of truth: printed JSON, not the model wording.",
            "# The READY summary may say release-ready; that is advisory.",
        ],
        "Demo end. Both verdicts are from real model-backed runs.",
        32.1,
    )

    duration = sum(item[2] for item in scenes)
    if not 60 <= duration <= 300:
        raise SystemExit(f"demo duration {duration:.1f}s is outside 1–5 minutes")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    process = subprocess.Popen(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
            "-framerate", str(FPS), "-i", "-",
            "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "23", "-g", "1",
            "-movflags", "+faststart", str(OUTPUT),
        ],
        stdin=subprocess.PIPE,
    )
    assert process.stdin is not None
    frames_written = 0
    try:
        for lines, footer, seconds in scenes:
            image_bytes = frame(lines, footer).tobytes()
            frames_due = round((frames_written / FPS + seconds) * FPS) - frames_written
            for _ in range(frames_due):
                process.stdin.write(image_bytes)
            frames_written += frames_due
    finally:
        process.stdin.close()
    if process.wait() != 0:
        raise SystemExit("ffmpeg failed to encode the demo")
    print(f"{OUTPUT} {frames_written / FPS:.1f}s")


if __name__ == "__main__":
    main()
