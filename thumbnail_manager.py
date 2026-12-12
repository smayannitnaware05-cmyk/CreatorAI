
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps

BASE_DIR = Path(__file__).resolve().parent

THUMBNAIL_DIR = BASE_DIR / "thumbnails"
THUMBNAIL_DIR.mkdir(exist_ok=True)

MAX_SIZE = 2 * 1024 * 1024


def prepare_thumbnail(source_path):

    source = Path(source_path)

    if not source.is_file():
        raise FileNotFoundError(
            "Image not found."
        )

    with Image.open(source) as original:

        image = ImageOps.exif_transpose(original)
        image = image.convert("RGB")

        image = ImageOps.fit(
            image,
            (1280, 720),
            method=Image.Resampling.LANCZOS
        )

    output = THUMBNAIL_DIR / (
        f"thumbnail_{uuid4().hex[:12]}.jpg"
    )

    for quality in range(95, 24, -5):

        image.save(
            output,
            format="JPEG",
            quality=quality,
            optimize=True
        )

        if output.stat().st_size < MAX_SIZE:

            return {
                "success": True,
                "path": str(output),
                "width": 1280,
                "height": 720,
                "size_kb": round(
                    output.stat().st_size / 1024, 2
                )
            }

    output.unlink(missing_ok=True)

    raise ValueError(
        "Unable to compress thumbnail."
    )
