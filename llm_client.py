"""
llm_client.py
Let LLM decide: whether to generate emoji, and what the emoji looks like.

Mock mode: if LLM_API_KEY is missing or still a placeholder,
returns a fake reply with a mock emoji so the UI can be tested without a real key.
"""
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ.get("LLM_API_KEY", ""),
    base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
)

# Tool definition: LLM can "call" this tool to request emoji generation
EMOJI_TOOL = {
    "type": "function",
    "function": {
        "name": "create_emoji",
        "description": (
            "Create a custom emoji image when the conversation context calls for it. "
            "Use this when the user expresses an emotion, asks for an emoji, "
            "or when an emoji would naturally enhance the reply."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": (
                        "Short snake_case name for the emoji, e.g. 'happy_cat', "
                        "'steaming_pizza', 'cheer_up_sad'. "
                        "Only lowercase letters, numbers, and underscores."
                    ),
                },
                "description": {
                    "type": "string",
                    "description": (
                        "Visual description for image generation, e.g. "
                        "'a steaming pizza slice with melted cheese' or "
                        "'a smiling cat face with heart eyes'."
                    ),
                },
            },
            "required": ["name", "description"],
        },
    },
}

SYSTEM_PROMPT = """You are a helpful assistant that can create custom emoji images.

When to create an emoji:
- The user explicitly asks for an emoji (e.g. "make me a happy cat emoji")
- The conversation context strongly calls for an emoji (e.g. user says they feel sad, you want to cheer them up)
- An emoji would make the reply more expressive and natural

When NOT to create an emoji:
- Simple greetings like "hi", "hello", "how are you"
- Factual questions that need direct answers
- The user is asking for code, explanations, or technical help

Important rules:
- Do NOT use standard Unicode emoji characters (😀🎉) in your text reply.
- If you create a custom emoji, insert it in your reply using the exact syntax: <emoji>name</emoji>
- The name inside <emoji></emoji> MUST match the name you passed to create_emoji.
- Only create ONE emoji per reply unless the user asks for multiple.
"""


def _is_placeholder(value: str) -> bool:
    """Return True if the key looks like an unfilled placeholder."""
    if not value:
        return True
    lowered = value.lower()
    return "your_" in lowered or "here" in lowered or "placeholder" in lowered


def chat_with_emoji(user_message: str, emoji_inventory: dict) -> dict:
    """
    Call LLM, return reply text and (possibly) emoji generation request.

    Mock mode: if LLM_API_KEY is missing or a placeholder, returns fake data.
    """
    api_key = os.environ.get("LLM_API_KEY", "")

    # ---- MOCK MODE ----
    if _is_placeholder(api_key):
        print("[MOCK] No real LLM key — returning fake reply")
        return {
            "reply": (
                f"You said: '{user_message}'. "
                "Here is a mock emoji: <emoji>mock_smiley</emoji>"
            ),
            "emoji_requests": [{
                "name": "mock_smiley",
                "description": "a simple yellow smiley face",
            }],
        }

    # ---- REAL PATH ----
    inventory_text = ""
    if emoji_inventory:
        names = ", ".join(emoji_inventory.keys())
        inventory_text = f"\n\nExisting emojis you can reuse: {names}"

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + inventory_text},
        {"role": "user", "content": user_message},
    ]

    response = client.chat.completions.create(
        model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
        messages=messages,
        tools=[EMOJI_TOOL],
        tool_choice="auto",
        temperature=0.7,
    )

    choice = response.choices[0]
    reply = choice.message.content or ""
    emoji_requests = []

    if choice.message.tool_calls:
        for tool_call in choice.message.tool_calls:
            if tool_call.function.name == "create_emoji":
                args = json.loads(tool_call.function.arguments)
                emoji_requests.append({
                    "name": args["name"],
                    "description": args["description"],
                })

    return {
        "reply": reply,
        "emoji_requests": emoji_requests,
    }