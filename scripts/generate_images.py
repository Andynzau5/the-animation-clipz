
import os
import re
import time
import base64
from pathlib import Path

import requests

API_KEY = os.environ["HORDE_API_KEY"]
BASE_URL = "https://aihorde.net/api/v2"

HEADERS = {
    "apikey": API_KEY,
    "Client-Agent": "TheAnimationClipz:1.0:GitHubActions"
}


def get_latest_story():
    files = list(Path("stories").glob("*.md"))

    if not files:
        raise RuntimeError("No story Markdown file found.")

    return max(files, key=lambda p: p.stat().st_mtime)


def extract_character_descriptions(text):
    match = re.search(
        r"(?ims)^# CHARACTER DESCRIPTIONS\s*(.*?)(?=^# SCENE\s+1\b)",
        text
    )

    if match:
        return match.group(1).strip()

    return ""


def extract_scenes(story):
    text = story.read_text(encoding="utf-8")

    characters = extract_character_descriptions(text)

    headings = list(re.finditer(
        r"(?im)^# SCENE\s+(\d+)\s*$",
        text
    ))

    scenes = []

    for index, heading in enumerate(headings):
        scene_number = int(heading.group(1))

        if scene_number > 8:
            continue

        end = (
            headings[index + 1].start()
            if index + 1 < len(headings)
            else len(text)
        )

        scene_text = text[heading.end():end]

        prompt_match = re.search(
            r"\*\*Detailed anime visual prompt:\*\*\s*(.*?)(?=\n\*\*|\Z)",
            scene_text,
            re.IGNORECASE | re.DOTALL
        )

        if not prompt_match:
            print(f"Scene {scene_number}: prompt not found.")
            continue

        prompt = prompt_match.group(1).strip()

        if prompt:
            scenes.append({
                "number": scene_number,
                "prompt": prompt,
                "characters": characters
            })

    if not scenes:
        raise RuntimeError("No scene prompts were found.")

    return scenes


def submit_generation(prompt, characters):
    full_prompt = (
        "High quality cinematic anime illustration, "
        "beautiful detailed anime artwork, "
        "consistent character appearance, "
        "professional anime background art. "
        "Character reference descriptions: "
        + characters
        + " Scene description: "
        + prompt
    )

    payload = {
        "prompt": full_prompt,
        "params": {
            "width": 384,
            "height": 576,
            "steps": 10,
            "cfg_scale": 7,
            "sampler_name": "k_euler",
            "karras": True,
            "n": 1
        },
        "nsfw": False,
        "censor_nsfw": True,
        "r2": True,
        "shared": False
    }

    response = requests.post(
        f"{BASE_URL}/generate/async",
        headers=HEADERS,
        json=payload,
        timeout=60
    )

    if response.status_code not in (200, 202):
        raise RuntimeError(
            f"AI Horde submission failed: "
            f"{response.status_code} {response.text}"
        )

    data = response.json()

    if "id" not in data:
        raise RuntimeError(f"No generation ID returned: {data}")

    request_id = data["id"]

    print("Generation submitted:", request_id)

    return request_id


def wait_for_generation(request_id):
    url = f"{BASE_URL}/generate/check/{request_id}"

    for attempt in range(102):
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30
        )
        response.raise_for_status()

        status = response.json()

        print(
            f"Queue: {status.get('waiting', 0)} | "
            f"Processing: {status.get('processing', 0)} | "
            f"Finished: {status.get('finished', 0)}"
        )

        if status.get("faulted"):
            raise RuntimeError(f"Generation faulted: {status}")

        if status.get("done"):
            return

        if status.get("is_possible") is False:
            raise RuntimeError("No compatible workers available.")

        time.sleep(10)

    raise TimeoutError("Generation timed out after 17 minutes.")


def download_image(request_id, output_file):
    url = f"{BASE_URL}/generate/status/{request_id}"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=60
    )
    response.raise_for_status()

    data = response.json()
    generations = data.get("generations", [])

    if not generations:
        raise RuntimeError("No generated image returned.")

    image_data = generations[0].get("img")

    if not image_data:
        raise RuntimeError("Image data is missing.")

    if image_data.startswith("http"):
        image_response = requests.get(image_data, timeout=60)
        image_response.raise_for_status()
        image_bytes = image_response.content
    else:
        if image_data.startswith("data:"):
            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(image_data)

    output_file.write_bytes(image_bytes)

    print("Saved:", output_file)


def main():
    story = get_latest_story()

    print("Using story:", story)

    scenes = extract_scenes(story)

    print("Scenes found:", len(scenes))

    output_dir = Path("stories") / story.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    failures = []

    for scene in scenes:
        number = scene["number"]

        print(f"\nGenerating scene {number} of 8...")

        output_file = output_dir / f"scene_{number:02d}.webp"

        try:
            request_id = submit_generation(
                scene["prompt"],
                scene["characters"]
            )

            wait_for_generation(request_id)

            download_image(request_id, output_file)

        except Exception as error:
            print(f"Scene {number} failed: {error}")
            failures.append(number)

    successful = len(scenes) - len(failures)

    print("\nIMAGE GENERATION SUMMARY")
    print("Successful:", successful)
    print("Failed:", len(failures))

    if failures:
        print("Failed scene numbers:", failures)

        raise RuntimeError(
            "Some scenes failed. Check the logs and saved images."
        )

    print("SUCCESS: All eight anime scenes generated!")


if __name__ == "__main__":
    main()
