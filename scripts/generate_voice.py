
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

    return max(files, key=lambda f: f.stat().st_mtime)


def clean_speech(text):
    text = re.sub(r'\([^)]*\)', '', text)
    text = re.sub(r'\*+', '', text)
    text = text.strip(' "\'“”')
    return text.strip()


def extract_scenes(text):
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

        narration = ""
        dialogue = []

        narration_match = re.search(
            r"\*\*Narration:\*\*\s*(.*?)(?=\n\s*\d+\.\s*\*\*|\Z)",
            section,
            re.DOTALL
        )

        if narration_match:
            narration = narration_match.group(1).strip()

        dialogue_match = re.search(
            r"\*\*Character Dialogue:\*\*\s*(.*?)(?=\n\s*\d+\.\s*\*\*|\Z)",
            section,
            re.DOTALL
        )

        if dialogue_match:
            dialogue_text = dialogue_match.group(1)

            for character in ["Lyra", "Elijah"]:
                pattern = (
                    r"\*\*" + character + r":\*\*\s*(.*)"
                )

                match = re.search(pattern, dialogue_text)

                if match:
                    speech = clean_speech(match.group(1))

                    if speech:
                        dialogue.append((character, speech))

        if narration or dialogue:
            scenes.append({
                "number": number,
                "narration": narration,
                "dialogue": dialogue
            })

    return scenes


async def generate_voice(text, voice, output_file, pitch="+0Hz"):
    communication = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate="+0%",
        pitch=pitch
    )

    await communication.save(str(output_file))

    print("Generated:", output_file)


async def main():
    story = get_latest_story()

    print("Reading story:", story)

    text = story.read_text(encoding="utf-8")
    scenes = extract_scenes(text)

    if not scenes:
        raise RuntimeError("No narration or dialogue found.")

    audio_dir = STORY_DIR / story.stem / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    for scene in scenes:
        number = scene["number"]

        print(f"\nProcessing scene {number}")

        if scene["narration"]:
            await generate_voice(
                scene["narration"],
                VOICES["narrator"],
                audio_dir / f"scene_{number:02d}_narration.mp3"
            )

        for character, speech in scene["dialogue"]:
            print(f"Dialogue detected for {character}: {speech}")

            await generate_voice(
                speech,
                VOICES[character],
                audio_dir / f"scene_{number:02d}_{character.lower()}.mp3",
                pitch="-8Hz" if character == "Elijah" else "+2Hz"
            )

    print("\nSUCCESS: Voice generation completed!")


if __name__ == "__main__":
    asyncio.run(main())
