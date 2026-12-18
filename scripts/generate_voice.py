import asyncio
import re
from pathlib import Path

import edge_tts


STORY_DIR = Path("stories")

VOICES = {
    "narrator": "en-US-GuyNeural",
    "Lyra": "en-US-JennyNeural",
    "Elijah": "en-US-DavisNeural",
}


def get_latest_story():
    files = list(STORY_DIR.glob("*.md"))

    if not files:
        raise RuntimeError("No story file found.")

    return max(files, key=lambda file: file.stat().st_mtime)


def extract_scene_content(text):
    headings = list(re.finditer(
        r"(?im)^# SCENE\s+(\d+)\s*$",
        text
    ))

    scenes = []

    for index, heading in enumerate(headings):
        number = int(heading.group(1))

        end = (
            headings[index + 1].start()
            if index + 1 < len(headings)
            else len(text)
        )

        section = text[heading.end():end]

        narration_match = re.search(
            r"\*\*Narration:\*\*\s*(.*?)(?=\n\d+\.\s*\*\*|\Z)",
            section,
            re.DOTALL
        )

        narration = (
            narration_match.group(1).strip()
            if narration_match else ""
        )

        dialogue = []

        dialogue_section = re.search(
            r"\*\*Character Dialogue:\*\*\s*(.*?)(?=\n\d+\.\s*\*\*|\Z)",
            section,
            re.DOTALL
        )

        if dialogue_section:
            for line in dialogue_section.group(1).splitlines():
                match = re.search(
                    r"\*\*([A-Za-z]+):\*\*\s*(.*)",
                    line
                )

                if not match:
                    continue

                character = match.group(1)
                speech = match.group(2).strip()

                speech = re.sub(
                    r'^[("“]?\([^)]*\)[)"”]?\s*',
                    "",
                    speech
                )

                speech = speech.strip(' "\'“”')

                if speech and character in VOICES:
                    dialogue.append((character, speech))

        if narration or dialogue:
            scenes.append({
                "number": number,
                "narration": narration,
                "dialogue": dialogue
            })

    return scenes


async def generate_voice(text, voice, output_file, pitch="+0Hz"):
    if not text:
        return

    communication = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate="+0%",
        pitch=pitch
    )

    await communication.save(str(output_file))

    print("Voice saved:", output_file)


async def main():
    story = get_latest_story()

    print("Using story:", story)

    scenes = extract_scene_content(
        story.read_text(encoding="utf-8")
    )

    if not scenes:
        raise RuntimeError("No narration or dialogue found.")

    audio_dir = STORY_DIR / story.stem / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    for scene in scenes:
        number = scene["number"]

        print(f"\nGenerating voices for scene {number}...")

        if scene["narration"]:
            await generate_voice(
                scene["narration"],
                VOICES["narrator"],
                audio_dir / f"scene_{number:02d}_narration.mp3"
            )

        for character, speech in scene["dialogue"]:
            await generate_voice(
                speech,
                VOICES[character],
                audio_dir / (
                    f"scene_{number:02d}_{character.lower()}.mp3"
                ),
                pitch="-8Hz" if character == "Elijah" else "+2Hz"
            )

    print("\nSUCCESS: All available voice clips generated!")
    print("Audio folder:", audio_dir)


if __name__ == "__main__":
    asyncio.run(main())
