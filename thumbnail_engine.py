
import subprocess
import shutil

from pathlib import Path
from io import BytesIO

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageEnhance,
    ImageFilter,
    ImageOps
)

BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"
OUTPUT_DIR = BASE_DIR / "thumbnails"

OUTPUT_DIR.mkdir(exist_ok=True)

WIDTH = 1280
HEIGHT = 720


def extract_frame(video_path, timestamp):

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg not found.")

    result = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel", "error",
            "-ss", str(timestamp),
            "-i", str(video_path),
            "-frames:v", "1",
            "-f", "image2pipe",
            "-vcodec", "png",
            "pipe:1"
        ],
        capture_output=True,
        check=True,
        timeout=60
    )

    return Image.open(
        BytesIO(result.stdout)
    ).convert("RGB")


def get_font(size):

    fonts = [
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/ariblk.ttf",
        "C:/Windows/Fonts/arialbd.ttf"
    ]

    for font in fonts:
        if Path(font).exists():
            return ImageFont.truetype(font, size)

    return ImageFont.load_default(size=size)


def fit_font(text, max_width, max_size):

    for size in range(max_size, 19, -2):

        font = get_font(size)

        if font.getlength(text) <= max_width:
            return font

    return get_font(18)


def draw_financial_graph(image):

    points = [
        (0, 30),
        (110, 95),
        (170, 65),
        (280, 150),
        (360, 125),
        (470, 235),
        (550, 205),
        (650, 325),
        (740, 280),
        (840, 415),
        (920, 380),
        (1040, 510),
        (1120, 470),
        (1280, 660)
    ]

    glow = Image.new(
        "RGBA", image.size, (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(glow)

    draw.line(
        points,
        fill=(255, 0, 0, 210),
        width=22,
        joint="curve"
    )

    glow = glow.filter(
        ImageFilter.GaussianBlur(16)
    )

    image = Image.alpha_composite(image, glow)

    graph = Image.new(
        "RGBA", image.size, (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(graph)

    draw.line(
        points,
        fill=(255, 35, 35, 240),
        width=7,
        joint="curve"
    )

    return Image.alpha_composite(image, graph)


def generate_thumbnail(
    filename,
    timestamp,
    headline_top,
    headline_bottom,
    label="MARKET AUTOPSY",
    variation=1
):

    video_path = (VIDEO_DIR / filename).resolve()

    if not video_path.is_relative_to(
        VIDEO_DIR.resolve()
    ):
        raise ValueError("Invalid video path.")

    if not video_path.is_file():
        raise FileNotFoundError(filename)

    frame = extract_frame(
        video_path, timestamp
    )

    frame = ImageOps.fit(
        frame,
        (WIDTH, HEIGHT),
        method=Image.Resampling.LANCZOS
    )

    frame = ImageEnhance.Contrast(
        frame
    ).enhance(1.35)

    frame = ImageEnhance.Color(
        frame
    ).enhance(0.65)

    frame = ImageEnhance.Sharpness(
        frame
    ).enhance(1.5)

    image = frame.convert("RGBA")

    # Dark cinematic gradient behind text.

    overlay = Image.new(
        "RGBA", image.size, (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(overlay)

    for x in range(WIDTH):

        alpha = int(
            225 * max(0, 1 - x / 1000)
        )

        draw.line(
            [(x, 0), (x, HEIGHT)],
            fill=(0, 0, 0, alpha)
        )

    image = Image.alpha_composite(
        image, overlay
    )

    image = draw_financial_graph(image)

    draw = ImageDraw.Draw(image)

    # Small documentary label.

    label_font = fit_font(label, 650, 34)

    draw.text(
        (55, 135),
        label,
        font=label_font,
        fill="white",
        stroke_width=2,
        stroke_fill="black"
    )

    # Large white headline.

    top_font = fit_font(
        headline_top, 710, 220
    )

    draw.text(
        (45, 195),
        headline_top,
        font=top_font,
        fill=(250, 250, 250),
        stroke_width=5,
        stroke_fill="black",
        anchor="lt"
    )

    # Large red headline.

    bottom_font = fit_font(
        headline_bottom, 770, 175
    )

    draw.text(
        (45, 445),
        headline_bottom,
        font=bottom_font,
        fill=(255, 25, 25),
        stroke_width=5,
        stroke_fill="black",
        anchor="lt"
    )

    output = OUTPUT_DIR / (
        f"{video_path.stem}_thumbnail_{variation}.jpg"
    )

    image.convert("RGB").save(
        output,
        "JPEG",
        quality=90,
        optimize=True
    )

    return str(output)


if __name__ == "__main__":

    print("Generating thumbnail variations...")

    variations = [
        (12, "DREAM", "TO DISASTER"),
        (35, "ICON", "TO BANKRUPT"),
        (95, "THE DREAM", "COLLAPSED")
    ]

    for index, item in enumerate(
        variations, start=1
    ):

        timestamp, top, bottom = item

        try:

            output = generate_thumbnail(
                filename="done.mp4",
                timestamp=timestamp,
                headline_top=top,
                headline_bottom=bottom,
                variation=index
            )

            print("Created:", output)

        except Exception as error:

            print("Failed:", error)

    print("Thumbnail generation finished.")
