# LLM Emoji Scene

An LLM-powered chat app where the model decides when to create a custom emoji, generates it as an image, and inserts it into the conversation.

## How it works

1. **LLM decides** (`llm_client.py`) — uses tool calling to request an emoji when context calls for it
2. **Image generation** (`emoji_gen.py`) — generates the emoji via FLUX API (or a placeholder in mock mode)
3. **Tag parsing** (`parser.py`) — finds `<emoji>name</emoji>` tags and replaces them with images
4. **UI** (`app.py`) — Gradio chat interface

## Requirements

- Python 3.10+
- An OpenAI-compatible LLM API key (or none — see Mock Mode)
- A Black Forest Labs FLUX API key (or none — see Mock Mode)

## Setup

### 1. Clone the repository

    git clone https://github.com/YOUR_USERNAME/emoji-scene.git
    cd emoji-scene

### 2. Create a virtual environment

    python -m venv .venv
    # Windows:
    .venv\Scripts\activate
    # macOS/Linux:
    source .venv/bin/activate

### 3. Install dependencies

    pip install -r requirements.txt

### 4. Create the .env file

Copy `.env.example` to `.env`, then fill in your keys:

    BFL_API_KEY=your_flux_api_key
    LLM_API_KEY=your_llm_api_key
    LLM_BASE_URL=https://api.openai.com/v1
    LLM_MODEL=gpt-4o-mini

**Option A — Real keys:**

- `LLM_API_KEY`: from platform.openai.com/api-keys (or any OpenAI-compatible provider: DeepSeek, OpenRouter, etc.)
- `BFL_API_KEY`: from dashboard.bfl.ai

**Option B — Mock mode (no keys needed):**

Leave the keys as placeholders (e.g. `your_llm_api_key_here`). The app detects placeholder values and runs in mock mode — it returns canned replies and a yellow placeholder PNG so you can test the full UI pipeline without spending money.

### 5. Run the app

    python app.py

Open the URL printed in the terminal (usually http://127.0.0.1:7860) in your browser.

## Testing

Try these messages:

| Input | Expected behavior |
|-------|-------------------|
| Make me a happy cat emoji | Generates and displays a cat emoji image |
| I feel sad today | LLM decides to comfort you with an emoji |
| What is Python? | Answers directly, no emoji (real key only) |

In mock mode, every message returns a canned reply with a yellow placeholder image.

## Project structure

    emoji-scene/
      app.py              Gradio UI + main flow
      llm_client.py       LLM decision (tool calling)
      emoji_gen.py        Image generation (FLUX + mock fallback)
      parser.py           emoji tag parsing
      requirements.txt
      .env.example        Template for API keys (no real keys)
      .gitignore          Excludes .env, __pycache__, generated_emojis
      README.md

## Notes

- `.env` is gitignored — never commit real API keys.
- `generated_emojis/` is created at runtime and also gitignored.
- Mock mode is automatic when keys are missing or contain placeholder text (`your_`, `here`, `placeholder`).