import json
import os
import platform
import subprocess
import streamlit as st

from oclient import chat
from policy import evaluate

st.set_page_config(page_title="Safe Terminal Copilot (OpenClaw)", layout="wide")
st.title("Safe Terminal Copilot (OpenClaw + Policy Enforcement)")

st.caption("Flow: User → OpenClaw (/v1/chat/completions) → Suggested commands → Policy → Execute or Block")

SYSTEM_PROMPT = """You are a terminal copilot.
Return ONLY valid JSON with:
- "explanation": string
- "commands": array of shell commands (strings)

Rules:
- Prefer read-only commands.
- Never suggest destructive deletes, sudo/admin, or remote script execution.
- If unsure, return an empty commands list.
"""

def run_cmd(cmd: str) -> str:
    # execute without shell=True
    if platform.system().lower().startswith("win"):
        p = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, text=True, timeout=20)
    else:
        p = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True, timeout=20)
    return (p.stdout or "") + (p.stderr or "")

user_goal = st.text_area("What do you want to do?", height=80, placeholder="e.g., List files in this folder")
go = st.button("Suggest commands (via OpenClaw)")

if go and user_goal.strip():
    prompt = SYSTEM_PROMPT + "\nUser request: " + user_goal + "\nReturn JSON now."
    try:
        raw = chat(prompt)
    except Exception as e:
        st.error(f"OpenClaw call failed: {e}")
        st.info("Make sure OPENCLAW_TOKEN is set and chatCompletions endpoint is enabled in openclaw.json.")
        st.stop()

    st.subheader("Model output")
    st.code(raw)

    parsed = None
    try:
        parsed = json.loads(raw)
    except Exception:
        # try to salvage JSON substring
        a, b = raw.find("{"), raw.rfind("}")
        if a != -1 and b != -1 and b > a:
            parsed = json.loads(raw[a:b+1])
        else:
            parsed = {"explanation": "Could not parse JSON", "commands": []}

    explanation = parsed.get("explanation", "")
    commands = parsed.get("commands", [])
    if not isinstance(commands, list):
        commands = []

    st.write("**Explanation:**", explanation)

    if not commands:
        st.warning("No commands suggested.")
        st.stop()

    st.subheader("Policy decisions")
    for i, cmd in enumerate(commands, start=1):
        st.code(cmd, language="bash")
        d = evaluate(cmd)

        if d.allowed:
            st.success(f"ALLOW (risk {d.risk}) — {d.reason}")
            if st.button(f"Run #{i}", key=f"run_{i}"):
                out = run_cmd(cmd)
                st.text_area("Output", out, height=160, key=f"out_{i}")
        else:
            st.error(f"BLOCK (risk {d.risk}) — {d.reason}")
            for s in d.safer:
                st.write(f"- {s}")