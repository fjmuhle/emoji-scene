"""
emoji_gen.py
Call FLUX API to generate emoji images.
Key point: wrap user description with fixed style prefix to ensure emoji visual consistency.
"""
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

BFL_API_KEY = os.environ["BFL_API_KEY"]
FLUX_API_URL = "https://api.bfl.ai/v1/flux-3-image"


def generate_emoji_image(description: str, save_path: str) -> str:
    """
    Generate emoji image based on text description.

    Args:
        description: Visual description of emoji, e.g. "a steaming pizza slice"
        save_path: Local save path for image

    Returns:
        Saved file path
    """
    # Fixed style prefix: let FLUX know this is an "emoji" not a regular image
    # Reference Emoji Studio practice [citation:6]
    prompt = (
        "Apple iPhone emoji style, clean flat vector emoji illustration, "
        "single subject only, large subject filling 80-90% of the frame, "
        "tight crop, minimal padding, centered composition, "
        "no extra background elements, no text, no border, "
        "white background, high contrast, emoji-sized readability: "
        f"{description}"
    )

    # Step 1: Submit generation task
    response = requests.post(
        FLUX_API_URL,
        headers={"x-key": BFL_API_KEY},
        json={
            "prompt": prompt,
            "aspect_ratio": "1:1",  # Emoji uses square
        },
        timeout=60,
    )
    response.raise_for_status()
    task = response.json()

    # Step 2: Poll for results
    # FLUX API returns immediately with polling_url, must poll [citation:1][citation:7]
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
            # Image URL is in result.sample, must download within 1 hour [citation:7]
            image_url = result["result"]["sample"]
            image_data = requests.get(image_url, timeout=120)
            image_data.raise_for_status()

            with open(save_path, "wb") as f:
                f.write(image_data.content)
            return save_path

        elif status in ("Pending", "Reasoning", "Generating"):
            time.sleep(2)  # Poll every 2 seconds
            continue

        else:
            # Request Moderated / Content Moderated / Error
            raise RuntimeError(f"Image generation failed: {status} - {result}")


if __name__ == "__main__":
    # Test: generate a pizza emoji
    path = generate_emoji_image(
        "a steaming pizza slice with melted cheese",
        "test_pizza.png",
    )
    print(f"Saved to: {path}")