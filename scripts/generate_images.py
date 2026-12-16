
import os
import re
import json
import base64
from pathlib import Path
from datetime import date

import requests

API_URL = "https://ai.api.nvidia.com/v1/cosmos/nvidia/cosmos3-nano"
API_KEY = os.environ["NVIDIA_API_KEY"]

today = date.today().isoformat()
stories_dir = Path("stories")

# Find today's generated story
story_files = sorted(stories_dir.glob(f"{today}*.md"))

if not story_files:
    raise FileNotFoundError(f"No story found for {today}")

story_text = story_files[-1].read_text(encoding="utf-8")

# Extract the eight scene visual prompts
pattern = r"Detailed anime visual prompt:\s*(.*?)(?=\n\s*\d+\.\s*\*\*(?:Camera Movement|Sound Effects)|\n# SCENE|\Z)"
prompts = re.findall(pattern, story_text, re.I | re.S)

if not prompts:
    raise ValueError("No visual prompts found in story.")

output_dir = stories_dir / today
output_dir.mkdir(parents=True, exist_ok=True)

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "Accept": "application/json"
}

# First test only one image
prompt = (
    "Create a vertical 9:16 cinematic anime illustration. "
    "An elderly Japanese watchmaker, age 78, thin silver-white "
    "hair, round wire-rimmed glasses, kind hazel eyes, wearing "
    "an emerald-green cardigan over a white shirt. He is working "
    "on a brass pocket watch in a detailed old Tokyo clock shop. "
    "Emotional atmosphere, beautiful lighting, detailed anime art. "
    + prompts[0].strip()
)

payload = {
    "model_mode": "text2image",
    "prompt": prompt[:18000],
    "resolution": "720_9_16",
    "num_inference_steps": 35,
    "guidance_scale": 6
}

response = requests.post(
    API_URL,
    headers=headers,
    json=payload,
    timeout=300
)

if not response.ok:
    raise RuntimeError(
        f"NVIDIA API error {response.status_code}: "
        f"{response.text[:1000]}"
    )

result = response.json()

if not result.get("b64_image"):
    raise RuntimeError(
        "NVIDIA returned no image. Response: "
        + json.dumps(result)[:1000]
    )

image_bytes = base64.b64decode(result["b64_image"])

image_path = output_dir / "scene_01.jpg"
image_path.write_bytes(image_bytes)

print(f"Image successfully saved: {image_path}")
