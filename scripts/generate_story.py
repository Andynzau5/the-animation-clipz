
import os
import re
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from google import genai

# ---------------------------------
# THE ANIMATION CLIPZ
# Daily Anime Story Generator
# ---------------------------------

KENYA_TZ = ZoneInfo("Africa/Nairobi")
TODAY = datetime.now(KENYA_TZ).date()

OUTPUT_DIR = Path("stories")
OUTPUT_DIR.mkdir(exist_ok=True)

API_KEY = os.environ.get("GEMINI_API_KEY")

MODEL = os.environ.get(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing.")

client = genai.Client(api_key=API_KEY)

PROMPT = """
You are the head writer and creative director
for a YouTube Shorts channel called
THE ANIMATION CLIPZ.

Create ONE original, emotionally engaging
anime-style short film.

VIDEO REQUIREMENTS:

- Duration: 45 to 60 seconds.
- Format: Vertical 9:16.
- Exactly 8 cinematic scenes.
- Strong emotional hook in the opening.
- Original plot with an unexpected development.
- Natural character dialogue.
- A satisfying or thought-provoking ending.

STORY THEMES:

Love, friendship, betrayal, sacrifice,
kindness, courage, family, loneliness,
hope and unexpected human connections.

CHARACTER CONSISTENCY:

Before the scenes, describe every character.
Include age, hairstyle, clothing, facial features
and other distinguishing details.

Repeat relevant character details in visual
prompts to maintain visual consistency.

OUTPUT FORMAT:

# VIDEO TITLE

# STORY CONCEPT

# CHARACTER DESCRIPTIONS

# SCENE 1 to SCENE 8

For every scene provide:

1. Duration in seconds.
2. Narration.
3. Character dialogue, if applicable.
4. Detailed anime visual prompt.
5. Camera movement.
6. Sound effects and music direction.

# YOUTUBE METADATA

Provide:
- An engaging YouTube title.
- A short description.
- Five relevant hashtags.
- A short comment question to encourage engagement.

IMPORTANT:

Write an actual story, not a motivational lecture.
Avoid generic plots and repetitive story ideas.
Make the audience emotionally invested.
Keep narration concise enough for a 45-60
second video.

Return the complete result in Markdown.
Do not include explanations outside the requested
story format.
"""


def create_story():
    print("Generating today's anime story...")

    response = client.interactions.create(
        model=MODEL,
        input=PROMPT
    )

    story = response.output_text

    if not story or len(story.strip()) < 500:
        raise RuntimeError("Story generation returned insufficient content.")

    # Extract a clean title for the filename
    match = re.search(
        r"(?im)^# VIDEO TITLE\s*\n+(.+)$",
        story
    )

    title = match.group(1).strip() if match else "Anime Story"

    safe_title = re.sub(
        r"[^a-zA-Z0-9]+",
        "-",
        title
    ).strip("-").lower()[:60]

    filename = (
        f"{TODAY.isoformat()}-{safe_title}.md"
    )

    output_file = OUTPUT_DIR / filename

    if output_file.exists():
        print("Today's story already exists.")
        return

    document = f"""# THE ANIMATION CLIPZ

Generated: {TODAY.isoformat()}

Model: {MODEL}

---

{story}
"""

    output_file.write_text(
        document,
        encoding="utf-8"
    )

    print(f"Story successfully saved: {output_file}")


if __name__ == "__main__":
    create_story()
