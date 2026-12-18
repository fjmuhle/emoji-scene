"""
parser.py
Parse <emoji>name</emoji> tags in LLM replies, replace with actual image paths.

Key point: do not use regex to blindly replace, but split and reconstruct segment by segment,
ensuring non-emoji text is not affected.
"""
import re


def parse_emoji_tags(text: str, emoji_inventory: dict) -> list:
    """
    Parse <emoji>name</emoji> in text, return renderable segments.

    Args:
        text: LLM reply text, e.g. "Hello <emoji>happy_cat</emoji> world"
        emoji_inventory: {name: {"description": ..., "path": ...}}

    Returns:
        List of segments:
        [
            {"type": "text", "content": "Hello "},
            {"type": "emoji", "name": "happy_cat", "path": "/tmp/happy_cat.png"},
            {"type": "text", "content": " world"},
        ]
    """
    # Match <emoji>name</emoji>, name allows lowercase letters, numbers, underscores
    pattern = r"<emoji>([a-z0-9_]+)</emoji>"

    segments = []
    last_end = 0

    for match in re.finditer(pattern, text):
        # Text before tag
        if match.start() > last_end:
            segments.append({
                "type": "text",
                "content": text[last_end:match.start()],
            })

        emoji_name = match.group(1)

        # Check if emoji exists in inventory
        if emoji_name in emoji_inventory:
            segments.append({
                "type": "emoji",
                "name": emoji_name,
                "path": emoji_inventory[emoji_name]["path"],
            })
        else:
            # Emoji not found: keep original tag text, avoid broken image
            # Reference: unknown name stays literal [citation:12]
            segments.append({
                "type": "text",
                "content": match.group(0),
            })

        last_end = match.end()

    # Remaining text after last tag
    if last_end < len(text):
        segments.append({
            "type": "text",
            "content": text[last_end:],
        })

    return segments


def render_to_markdown(segments: list) -> str:
    """
    Convert segments to Gradio Chatbot renderable Markdown.
    Emoji segments become ![](path) image syntax.
    """
    parts = []
    for seg in segments:
        if seg["type"] == "text":
            parts.append(seg["content"])
        elif seg["type"] == "emoji":
            # Gradio Chatbot supports Markdown images
            parts.append(f"![{seg['name']}]({seg['path']})")
    return "".join(parts)