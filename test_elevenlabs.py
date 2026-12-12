import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from elevenlabs import VoiceSettings

load_dotenv(".env", override=True)

client = ElevenLabs(
    api_key=os.getenv("ELEVENLABS_API_KEY")
)

voices = {
    "1": ("Chris", "iP95p4xoKVk53GoZ742B"),
    "2": ("Will", "bIHbv24MWmeRgasZH58o"),
    "3": ("Charlie", "IKne3meq5aSn9XLyUdCD"),
    "4": ("Liam", "TX3LPaxmHKxFdv7VOQHJ"),
    "5": ("Roger", "CwhRBWXzGAHq8TQ4Fs17")
}

print("\n===== CREATOR AI VOICE LAB =====\n")

for number, (name, voice_id) in voices.items():
    print(f"{number}. {name}")

choice = input("\nSelect a voice (1-5): ")

if choice not in voices:
    print("Invalid choice")
    exit()

name, voice_id = voices[choice]

print(f"\nGenerating {name}'s voice...")

audio = client.text_to_speech.convert(
    voice_id=voice_id,
    model_id="eleven_multilingual_v2",
    output_format="mp3_44100_128",
    text=(
        "अरे भाई! क्या हाल है? "
        "आज कुछ बड़ा करते हैं। "
        "तू बस वीडियो बना, बाकी title, description "
        "और upload की tension मेरे ऊपर छोड़ दे। "
        "चल, शुरू करते हैं!"
    ),
    voice_settings=VoiceSettings(
        stability=0.40,
        similarity_boost=0.75,
        style=0.20,
        use_speaker_boost=True
    )
)

filename = f"voice_test_{name}.mp3"

with open(filename, "wb") as file:
    for chunk in audio:
        if chunk:
            file.write(chunk)

print(f"\n{name}'s voice generated successfully!")

os.startfile(os.path.abspath(filename))