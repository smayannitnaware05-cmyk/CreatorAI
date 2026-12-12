
import asyncio
import edge_tts
import tempfile
import os

from voice_engine import play_audio

VOICES = [
    "en-US-AndrewMultilingualNeural",
    "en-US-BrianMultilingualNeural",
    "en-GB-RyanNeural",
    "en-IN-AaravNeural",
    "hi-IN-PrabhatNeural"
]

TEXT = (
    "Hey bro! मैं तैयार हूँ। "
    "तेरी video का analysis complete हो गया है। "
    "अब कुछ बड़ा करते हैं!"
)


async def test_voices():

    for index, voice in enumerate(VOICES, 1):

        print(f"\nVoice {index}: {voice}")

        fd, path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)

        try:

            communicate = edge_tts.Communicate(
                text=TEXT,
                voice=voice,
                rate="+5%",
                pitch="-2Hz"
            )

            await communicate.save(path)

            play_audio(path)

        except Exception as error:

            print("Voice unavailable:", error)

        finally:

            if os.path.exists(path):
                os.remove(path)

        input("Press Enter for next voice...")


asyncio.run(test_voices())
