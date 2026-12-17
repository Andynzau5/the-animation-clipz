
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

STORY_DIR = Path("stories")

WIDTH = 1080
HEIGHT = 1920
SCENE_DURATION = 6
FPS = 30


def find_latest_story_folder():
    folders = [
        folder for folder in STORY_DIR.iterdir()
        if folder.is_dir()
        and any(folder.glob("scene_01.*"))
    ]

    if not folders:
        raise RuntimeError("No generated scene folder found.")

    return max(folders, key=lambda p: p.stat().st_mtime)


def find_scene(folder, number):
    for extension in [".webp", ".png", ".jpg", ".jpeg"]:
        image = folder / f"scene_{number:02d}{extension}"

        if image.exists():
            return image

    raise FileNotFoundError(
        f"Scene {number} image is missing."
    )


def prepare_images(folder):
    prepared = folder / "prepared"
    prepared.mkdir(exist_ok=True)

    files = []

    for number in range(1, 9):
        source = find_scene(folder, number)

        output = prepared / f"scene_{number:02d}.jpg"

        with Image.open(source) as image:
            image = image.convert("RGB")

            image = ImageOps.fit(
                image,
                (WIDTH, HEIGHT),
                method=Image.Resampling.LANCZOS
            )

            image.save(
                output,
                "JPEG",
                quality=92
            )

        files.append(output)

        print("Prepared:", output)

    return files


def create_video(images, output):
    command = [
        "ffmpeg",
        "-y"
    ]

    for image in images:
        command.extend([
            "-loop", "1",
            "-t", str(SCENE_DURATION),
            "-i", str(image)
        ])

    filters = []

    for index in range(8):
        filters.append(
            f"[{index}:v]"
            f"fps={FPS},"
            f"scale={WIDTH}:{HEIGHT},"
            f"setsar=1,"
            f"format=yuv420p,"
            f"setpts=PTS-STARTPTS"
            f"[v{index}]"
        )

    inputs = "".join(
        f"[v{index}]"
        for index in range(8)
    )

    filters.append(
        f"{inputs}"
        f"concat=n=8:v=1:a=0,"
        f"format=yuv420p"
        f"[out]"
    )

    command.extend([
        "-filter_complex",
        ";".join(filters),
        "-map", "[out]",
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-r", str(FPS),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output)
    ])

    print("Creating video...")

    subprocess.run(command, check=True)

    print("VIDEO CREATED:", output)


def main():
    folder = find_latest_story_folder()

    print("Using story folder:", folder)

    images = prepare_images(folder)

    output = folder / "final_video.mp4"

    create_video(images, output)

    print("\nSUCCESS!")
    print("Your anime video is ready:", output)


if __name__ == "__main__":
    main()
