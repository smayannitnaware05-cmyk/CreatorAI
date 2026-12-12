
import os
from pathlib import Path
from io import BytesIO

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image, ImageOps

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

OUTPUT_DIR = Path(__file__).resolve().parent / "thumbnails"
OUTPUT_DIR.mkdir(exist_ok=True)

MODEL = "gemini-3.1-flash-lite-image"



prompt = """
Create a premium, high-impact YouTube thumbnail
for Market Autopsy, a business failure documentary channel.

SUBJECT:
The financial collapse of the DeLorean Motor Company.

VISUAL COMPOSITION:
- Left 50%: massive, bold, condensed typography.
- Right 50%: photorealistic stainless steel
  DeLorean DMC-12 with gull-wing doors open.
- Abandoned automotive factory in the background.
- Dark storm clouds and industrial atmosphere.
- A glowing red downward financial graph
  cutting diagonally across the composition.
- Dramatic shadows and metallic reflections.

EXACT HEADLINE:
"DREAM"
"TO DISASTER"

TYPOGRAPHY:
- DREAM in massive distressed white lettering.
- TO DISASTER in massive blood-red lettering.
- Extremely bold condensed sans-serif font.
- Text must be readable at small mobile sizes.
- No additional headlines or unnecessary text.

COLOR PALETTE:
- Deep black
- Charcoal grey
- Metallic silver
- Intense crimson red
- Pure white

ART DIRECTION:
- Premium financial investigative documentary.
- Photorealistic cinematic composition.
- Dramatic corporate collapse atmosphere.
- Extremely high contrast.
- Powerful visual storytelling.
- Professional YouTube thumbnail design.
- No cartoon appearance.
- No watermarks.
- No video duration badge.
- Landscape 16:9 aspect ratio.
"""



print("Generating thumbnail using:", MODEL)

try:
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["TEXT", "IMAGE"]
        )
    )

    generated = False

    for part in response.parts or []:

        if part.inline_data and part.inline_data.mime_type.startswith("image/"):

            image = Image.open(
                BytesIO(part.inline_data.data)
            ).convert("RGB")

            image = ImageOps.fit(
                image,
                (1280, 720),
                method=Image.Resampling.LANCZOS
            )

            output = OUTPUT_DIR / "delorean_test.jpg"

            image.save(
                output,
                "JPEG",
                quality=90,
                optimize=True
            )

            print("Thumbnail generated successfully!")
            print("Saved to:", output)
            print("Size:", output.stat().st_size // 1024, "KB")

            generated = True
            break

    if not generated:
        print("No image was returned.")

except Exception as error:
    print("Image generation failed:")
    print(error)
