
import os
import re
import time
from pathlib import Path
from datetime import date

from google import genai

# Configuration
API_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

client = genai.Client(api_key=API_KEY)

PROMPT = """
You are the lead screenwriter for THE ANIMATION CLIPZ,
a YouTube channel producing original emotional anime short films.

Create ONE original, emotionally engaging anime story.

STORY REQUIREMENTS:
- Create an actual story, not a motivational lecture.
- Avoid generic plots and repetitive story ideas.
- Make the audience emotionally invested in the characters.
- Include an unusual but believable central situation.
- Build tension and emotional development.
- Give the ending a meaningful emotional payoff.
- Keep narration concise enough for a 45-60 second video.
- Use 8 scenes.
- Each scene should last approximately 5-8 seconds.
- Use original characters and settings.
- Maintain character appearance consistently across scenes.
- Do not imitate a specific filmmaker or animation studio.

RETURN THE COMPLETE RESULT IN MARKDOWN.

Use this exact structure:

# THE ANIMATION CLIPZ

# VIDEO TITLE
[Short compelling title]

# STORY CONCEPT
[Brief summary]

# CHARACTER DESCRIPTIONS
[Describe every main character, including age, appearance,
clothing and distinguishing features.]

# SCENE 1

1. **Duration:** [seconds]
2. **Narration:** [Concise narration]
3. **Character Dialogue:** [Dialogue or None]
4. **Detailed anime visual prompt:** [Detailed image prompt.
   Describe the characters, expressions, environment,
   lighting, composition and atmosphere. This must be
   suitable for an AI image generator.]
5. **Camera Movement:** [Camera direction]
6. **Sound Effects and Music Direction:** [Audio direction]

Repeat the same structure for SCENE 2 through SCENE 8.

Every scene must include a detailed anime visual prompt.
Keep character appearances consistent.

# YOUTUBE METADATA

- **YouTube Title:** [Title]
- **Description:** [Description]
- **Hashtags:** [Relevant hashtags]
- **Comment Question:** [A question encouraging comments]

Do not include explanations outside this format.
"""


def generate_with_retries():
    for attempt in range(5):
        try:
            print(f"Gemini generation attempt {attempt + 1}/5")

            response = client.interactions.create(
                model=MODEL,
                input=PROMPT
            )

            story = response.output_text

            if not story or len(story.strip()) < 500:
                raise RuntimeError(
                    "Gemini returned an incomplete story."
                )

            return story

        except Exception as error:
            message = str(error).lower()

            retryable = any(term in message for term in [
                "503",
                "429",
                "500",
                "502",
                "504",
                "high demand",
                "service_unavailable",
                "resource_exhausted",
                "too many requests"
            ])

            if not retryable or attempt == 4:
                raise

            wait = 10 * (2 ** attempt)

            print(
                f"Temporary Gemini error: {error}"
            )
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)


def create_story():
    print("Generating today's anime story...")

    story = generate_with_retries()

    title_match = re.search(
        r"(?im)^# VIDEO TITLE\s*\n+(.+)$",
        story
    )

    if not title_match:
        raise RuntimeError(
            "Story is missing the VIDEO TITLE heading."
        )

    title = title_match.group(1).strip()

    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        title.lower()
    ).strip("-")

    today = date.today().isoformat()

    output_dir = Path("stories")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"{today}-{slug}.md"

    output_file.write_text(
        story.strip() + "\n",
        encoding="utf-8"
    )

    print(f"Story successfully saved: {output_file}")


if __name__ == "__main__":
    create_story()

