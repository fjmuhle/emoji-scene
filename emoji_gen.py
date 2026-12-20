"""
emoji_gen.py
Call FLUX API to generate emoji images.

Mock mode: if BFL_API_KEY is missing or a placeholder,
creates a simple yellow placeholder PNG instead of calling FLUX.
"""
import os
import time
import struct
import zlib
import requests
from dotenv import load_dotenv

load_dotenv()

BFL_API_KEY = os.environ.get("BFL_API_KEY", "")
FLUX_API_URL = "https://api.bfl.ai/v1/flux-3-image"


def _is_placeholder(value: str) -> bool:
    """Return True if the key looks like an unfilled placeholder."""
    if not value:
        return True
    lowered = value.lower()
    return "your_" in lowered or "here" in lowered or "placeholder" in lowered


def _make_placeholder_png(save_path: str, width: int = 256, height: int = 256) -> str:
    """Create a solid yellow PNG using only stdlib (no external deps)."""
    # Yellow pixel RGB
    row = b"\x00" + b"\xff\xe0\x00" * width
    raw = row * height

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw))
    png += chunk(b"IEND", b"")

    with open(save_path, "wb") as f:
        f.write(png)
    return save_path


def generate_emoji_image(description: str, save_path: str) -> str:
    """
    Generate emoji image based on text description.
    Mock mode: writes a placeholder PNG instead of calling FLUX.
    """
    # ---- MOCK MODE ----
    if _is_placeholder(BFL_API_KEY):
        print("[MOCK] No real FLUX key — creating placeholder image")
        return _make_placeholder_png(save_path)

    # ---- REAL PATH ----
    prompt = (
        "Apple iPhone emoji style, clean flat vector emoji illustration, "
        "single subject only, large subject filling 80-90% of the frame, "
        "tight crop, minimal padding, centered composition, "
        "no extra background elements, no text, no border, "
        "white background, high contrast, emoji-sized readability: "
        f"{description}"
    )

    response = requests.post(
        FLUX_API_URL,
        headers={"x-key": BFL_API_KEY},
        json={
            "prompt": prompt,
            "aspect_ratio": "1:1",
        },
        timeout=60,
    )
    response.raise_for_status()
    task = response.json()

    polling_url = task["polling_url"]
    while True:
        poll_resp = requests.get(
            polling_url,
            headers={"x-key": BFL_API_KEY},
            timeout=30,
        )
        poll_resp.raise_for_status()
        result = poll_resp.json()

        status = result.get("status")
        if status == "Ready":
            image_url = result["result"]["sample"]
            image_data = requests.get(image_url, timeout=120)
            image_data.raise_for_status()

            with open(save_path, "wb") as f:
                f.write(image_data.content)
            return save_path

        elif status in ("Pending", "Reasoning", "Generating"):
            time.sleep(2)
            continue

        else:
            raise RuntimeError(f"Image generation failed: {status} - {result}")