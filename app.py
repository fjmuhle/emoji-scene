"""
app.py
LLM Emoji Scene main program.

Flow:
1. User inputs message
2. LLM decides whether to create emoji (tool calling)
3. If emoji needed, call FLUX to generate image
4. LLM reply contains <emoji>name</emoji> tags
5. Parser converts tags to image paths
6. Gradio Chatbot renders
"""
import os
import uuid
import gradio as gr

from llm_client import chat_with_emoji
from emoji_gen import generate_emoji_image
from parser import parse_emoji_tags, render_to_markdown

# Store generated emoji: {name: {"description": ..., "path": ...}}
emoji_inventory = {}

# Temporary directory for emoji images
EMOJI_DIR = "generated_emojis"
os.makedirs(EMOJI_DIR, exist_ok=True)


def respond(user_message: str, history: list):
    """
    Gradio callback: process user message, return updated chat history.
    """
    if not user_message.strip():
        return history, ""

    # Step 1: LLM decides reply + whether to generate emoji
    llm_result = chat_with_emoji(user_message, emoji_inventory)
    reply_text = llm_result["reply"]
    emoji_requests = llm_result["emoji_requests"]

    # Step 2: For each emoji request, generate image
    for req in emoji_requests:
        name = req["name"]
        description = req["description"]

        # Skip if already exists
        if name in emoji_inventory:
            continue

        save_path = os.path.join(EMOJI_DIR, f"{name}.png")
        try:
            generate_emoji_image(description, save_path)
            emoji_inventory[name] = {
                "description": description,
                "path": save_path,
            }
        except Exception as e:
            # Generation failed: do not add to inventory, tag will remain as text
            print(f"[ERROR] Failed to generate emoji '{name}': {e}")

    # Step 3: Parse <emoji> tags in reply, replace with images
    segments = parse_emoji_tags(reply_text, emoji_inventory)
    rendered_reply = render_to_markdown(segments)

    # Step 4: Update history
    history.append({"role": "user", "content": user_message})
    history.append({"role": "assistant", "content": rendered_reply})

    return history, ""


# Build Gradio interface
with gr.Blocks(title="LLM Emoji Scene") as demo:
    gr.Markdown("## LLM Emoji Scene\nAsk for an emoji, or just chat — the LLM decides when to create one.")

    chatbot = gr.Chatbot(
        type="messages",  # Use messages format, compatible with LLM API
        height=500,
        placeholder="Try: 'I feel sad today' or 'Make me a happy cat emoji'",
    )

    msg_input = gr.Textbox(
        placeholder="Type your message...",
        label="Message",
        lines=2,
    )

    with gr.Row():
        send_btn = gr.Button("Send", variant="primary")
        clear_btn = gr.ClearButton([msg_input, chatbot])

    # Bind events
    send_btn.click(
        respond,
        inputs=[msg_input, chatbot],
        outputs=[chatbot, msg_input],
    )
    msg_input.submit(
        respond,
        inputs=[msg_input, chatbot],
        outputs=[chatbot, msg_input],
    )

if __name__ == "__main__":
    demo.launch(share=False)