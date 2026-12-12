
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
from google import genai
from google.genai import types
from dotenv import load_dotenv
import os
import tempfile

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

MODEL = "gemini-3.5-flash-lite"
SAMPLE_RATE = 16000


def listen(duration=8):

    print("🎙️ Listening... Speak now!")

    recording = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16"
    )

    sd.wait()

    print("🧠 Understanding your voice...")

    audio_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        ) as temp:
            audio_path = temp.name

        write(audio_path, SAMPLE_RATE, recording)

        with open(audio_path, "rb") as audio:
            audio_bytes = audio.read()

        response = client.models.generate_content(
            model=MODEL,
            contents=[
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type="audio/wav"
                ),
                """
                Transcribe the user's speech accurately.
                The user may speak Hindi, English or Hinglish.
                Write Hinglish using Roman English letters.
                Preserve dates, times and instructions.
                Do not answer the user.
                Only return the transcription.
                If there is no speech, return an empty string.
                """
            ]
        )

        return (response.text or "").strip()

    finally:
        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)


if __name__ == "__main__":
    command = listen()
    print("\nYou said:", command)
