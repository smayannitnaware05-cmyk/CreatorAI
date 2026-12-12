
import asyncio
import edge_tts
import os
import tempfile
import subprocess

from pathlib import Path
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from elevenlabs import VoiceSettings

load_dotenv(
    Path(__file__).resolve().parent / ".env",
    override=True
)

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")

EDGE_VOICE = "hi-IN-MadhurNeural"


# PRIMARY VOICE ENGINE

def generate_elevenlabs_voice(text, output_file):

    if not ELEVENLABS_API_KEY or not ELEVENLABS_VOICE_ID:
        raise RuntimeError("ElevenLabs configuration missing")

    client = ElevenLabs(api_key=ELEVENLABS_API_KEY)

    audio = client.text_to_speech.convert(
        voice_id=ELEVENLABS_VOICE_ID,
        model_id="eleven_multilingual_v2",
        output_format="mp3_44100_128",
        text=text,
        voice_settings=VoiceSettings(
            stability=0.40,
            similarity_boost=0.75,
            style=0.20,
            use_speaker_boost=True
        )
    )

    with open(output_file, "wb") as file:
        for chunk in audio:
            if chunk:
                file.write(chunk)

    if os.path.getsize(output_file) == 0:
        raise RuntimeError("Empty audio received")


# BACKUP VOICE ENGINE

async def generate_edge_voice(text, output_file):

    communicate = edge_tts.Communicate(
        text=text,
        voice=EDGE_VOICE,
        rate="+8%",
        pitch="+2Hz"
    )

    await communicate.save(output_file)


# HIDDEN WINDOWS AUDIO PLAYER

def play_audio(output_file):

    script = """
    Add-Type -AssemblyName PresentationCore

    $player = New-Object System.Windows.Media.MediaPlayer
    $player.Open([Uri]$env:CREATOR_AUDIO_PATH)

    try {
        $deadline = (Get-Date).AddSeconds(15)

        while (-not $player.NaturalDuration.HasTimeSpan) {

            if ((Get-Date) -gt $deadline) {
                throw "Audio loading timed out"
            }

            Start-Sleep -Milliseconds 100
        }

        $duration = $player.NaturalDuration.TimeSpan.TotalMilliseconds

        $player.Volume = 1.0
        $player.Play()

        Start-Sleep -Milliseconds ([int]$duration + 300)
    }

    finally {
        $player.Close()
    }
    """

    env = os.environ.copy()
    env["CREATOR_AUDIO_PATH"] = output_file

    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-STA",
            "-Command",
            script
        ],
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True
    )


# MAIN SPEAK FUNCTION


def speak(text):

    if not text.strip():
        return

    fd, output_file = tempfile.mkstemp(
        suffix=".mp3",
        prefix="creator_ai_"
    )

    os.close(fd)

    try:

        print("[VOICE] Using ElevenLabs - Chris")

        generate_elevenlabs_voice(
            text,
            output_file
        )

        play_audio(output_file)

    except Exception as error:

        print("\n[VOICE ERROR]")
        print("Status:", getattr(
            error, "status_code", "Unknown"
        ))

        print("Details:", getattr(
            error, "body", str(error)
        ))

        print("[VOICE] Chris is temporarily unavailable.")
        print("[VOICE] Text-only mode activated.")

    finally:

        if os.path.exists(output_file):
            os.remove(output_file)


    try:

        try:
            print("[VOICE] Using ElevenLabs - Chris")
            generate_elevenlabs_voice(text, output_file)

        except Exception as error:
            print(
                "[VOICE] ElevenLabs unavailable:",
                getattr(error, "status_code", type(error).__name__)
            )
            print("[VOICE] Switching to Edge TTS")

            asyncio.run(
                generate_edge_voice(text, output_file)
            )

        play_audio(output_file)

    finally:

        if os.path.exists(output_file):
            os.remove(output_file)


# TEST

if __name__ == "__main__":

    speak(
        "अरे भाई! अब अपनी जोड़ी जम गई है। "
        "तू content बना, बाकी काम में तेरी मदद करूँगा। "
        "चल, कुछ बड़ा करते हैं!"
    )
