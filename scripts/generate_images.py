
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


def extract_first_scene_prompt(story):
    text = story.read_text(encoding="utf-8")

    match = re.search(
        r"\*\*Detailed anime visual prompt:\*\*\s*(.*?)(?=\n\*\*|\n# SCENE|\Z)",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        raise RuntimeError("First scene visual prompt not found.")

    prompt = match.group(1).strip()

    if not prompt:
        raise RuntimeError("First scene prompt is empty.")

    return prompt


def submit_generation(prompt):
    payload = {
        "prompt": (
            "High quality anime illustration, cinematic composition, "
            "beautiful detailed anime artwork, consistent characters. "
            + prompt
        ),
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

    print("Generation submitted:", data["id"])
    return data["id"]


def wait_for_generation(request_id):
    url = f"{BASE_URL}/generate/check/{request_id}"

    for attempt in range(54):
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=30
        )
        response.raise_for_status()

        status = response.json()

        print(
            "Waiting:", status.get("waiting", 0),
            "| Processing:", status.get("processing", 0),
            "| Finished:", status.get("finished", 0)
        )

        if status.get("faulted"):
            raise RuntimeError(f"Generation faulted: {status}")

        if status.get("done"):
            return

        time.sleep(10)

    raise TimeoutError("Image generation timed out after nine minutes.")


def download_image(request_id, story):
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
        raise RuntimeError(f"No generated image found: {data}")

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

    output_dir = Path("stories") / story.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "scene_01.webp"
    output_file.write_bytes(image_bytes)

    print("Image saved successfully:", output_file)


def main():
    story = get_latest_story()
    print("Using story:", story)

    prompt = extract_first_scene_prompt(story)

    request_id = submit_generation(prompt)
    wait_for_generation(request_id)
    download_image(request_id, story)

    print("First anime scene generated successfully!")


if __name__ == "__main__":
    main()
