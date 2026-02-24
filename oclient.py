import os
import requests

OPENCLAW_BASE = os.environ.get("OPENCLAW_BASE", "http://127.0.0.1:18789")
OPENCLAW_AGENT = os.environ.get("OPENCLAW_AGENT", "main")

def chat(prompt: str) -> str:
    """
    Calls OpenClaw's OpenAI-compatible Chat Completions endpoint:
    POST /v1/chat/completions
    """
    # Read token inside the function so env-var changes are picked up at call time
    token = os.environ.get("OPENCLAW_TOKEN", "")
    if not token:
        raise RuntimeError(
            "OPENCLAW_TOKEN is not set. "
            "Export the variable before starting Streamlit, e.g.:\n"
            "  $env:OPENCLAW_TOKEN = 'your-token'   (PowerShell)\n"
            "  set OPENCLAW_TOKEN=your-token         (CMD)"
        )

    url = f"{OPENCLAW_BASE}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "x-openclaw-agent-id": OPENCLAW_AGENT,
    }
    payload = {
        "model": "openclaw",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "stream": False,
    }
    r = requests.post(url, headers=headers, json=payload, timeout=120)
    r.raise_for_status()
    data = r.json()

    # Safely extract the reply content
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            f"Unexpected response structure from OpenClaw: {data}"
        ) from exc