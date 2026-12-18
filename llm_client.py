"""
llm_client.py
Let LLM decide: whether to generate emoji, and what the emoji looks like.

Key point: use tool calling to let LLM output structured "emoji generation request"
instead of letting it describe emoji in natural language.
"""
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
)

# Tool definition: LLM can "call" this tool to request emoji generation
# Schema is very simple: name + description [citation:6]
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

# System prompt: tell LLM when to use custom emoji, when not to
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

Example:
User: "I'm feeling really down today"
You: call create_emoji(name="cheer_up_sad", description="a warm smiling sun with soft rays")
Then reply: "I'm sorry to hear that. Here's something to brighten your day: <emoji>cheer_up_sad</emoji>"
"""


def chat_with_emoji(user_message: str, emoji_inventory: dict) -> dict:
    """
    Call LLM, return reply text and (possibly) emoji generation request.

    Args:
        user_message: User input
        emoji_inventory: Existing emoji dict {name: {"description": ..., "path": ...}}

    Returns:
        {
            "reply": str,              # LLM reply text (may contain <emoji> tags)
            "emoji_requests": list,    # [{"name": ..., "description": ...}, ...]
        }
    """
    # Tell LLM which emojis already exist, avoid duplicate generation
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
        tool_choice="auto",  # Let LLM decide whether to call tool
        temperature=0.7,
    )

    choice = response.choices[0]
    reply = choice.message.content or ""
    emoji_requests = []

    # Extract tool calls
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