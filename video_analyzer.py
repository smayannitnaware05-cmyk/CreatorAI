
import os
import time
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


def analyze_video(video_path):

    uploaded_file = client.files.upload(
        file=video_path
    )

    try:
        # Wait for Gemini to process the video
        for _ in range(120):
            if uploaded_file.state.name != "PROCESSING":
                break

            time.sleep(5)

            uploaded_file = client.files.get(
                name=uploaded_file.name
            )

        if uploaded_file.state.name != "ACTIVE":
            raise RuntimeError("Video processing failed or timed out.")

        prompt = """
        You are Creator AI, a professional YouTube strategist.

        Analyze the video's visuals, audio, dialogue,
        topic, storytelling and target audience.

        Generate:

        1. A brief video summary.
        2. Three engaging YouTube titles.
        3. The best recommended title.
        4. An SEO-friendly YouTube description.
        5. Five relevant hashtags.
        6. Fifteen relevant YouTube tags.
        7. A compelling thumbnail concept.
        8. The most suitable YouTube category.

        Keep titles under 100 characters.
        Avoid misleading clickbait and invented facts.
        Base your suggestions on the actual video.
        """

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[uploaded_file, prompt]
        )

        return response.text

    finally:
        # Remove the uploaded copy from Gemini
        client.files.delete(name=uploaded_file.name)
