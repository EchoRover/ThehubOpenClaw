import json
import os
import platform
import re
import subprocess
import streamlit as st

from oclient import chat
from policy import evaluate

st.set_page_config(page_title="Safe Terminal Copilot", layout="wide")
st.title("Safe Terminal Copilot (Ollama + Policy Enforcement)")
st.caption("Flow: User → Ollama qwen2.5:14b → Suggested commands → Policy → Execute or Block")

# ── Session state defaults ────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = None   # holds {explanation, commands} after a run
if "cmd_outputs" not in st.session_state:
    st.session_state.cmd_outputs = {}  # key: command index → output string

# ── Helpers ──────────────────────────────────────────────────────────────────
def extract_json(raw: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', raw, re.DOTALL | re.IGNORECASE)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    a, b = raw.find("{"), raw.rfind("}")
    if a != -1 and b > a:
        try:
            return json.loads(raw[a:b+1])
        except Exception:
            pass
    return {"explanation": "Could not parse JSON", "commands": []}


def run_cmd(cmd: str) -> str:
    if platform.system().lower().startswith("win"):
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True, text=True, timeout=20,
        )
    else:
        p = subprocess.run(["bash", "-lc", cmd], capture_output=True, text=True, timeout=20)
    return (p.stdout or "") + (p.stderr or "")

# ── Main UI ────────────────────────────────────────────────────────────────
user_goal = st.text_area("What do you want to do?", height=80, placeholder="e.g., List files in this folder")
go = st.button("Suggest commands")

if go and user_goal.strip():
    # Clear previous results and outputs when starting a new request
    st.session_state.cmd_outputs = {}
    with st.spinner("Asking the model..."):
        try:
            raw = chat(user_goal)
        except Exception as e:
            st.error(f"Model call failed:\n\n{e}")
            st.stop()

    parsed = extract_json(raw)
    st.session_state.results = {
        "raw": raw,
        "explanation": parsed.get("explanation", ""),
        "commands": parsed.get("commands", []) if isinstance(parsed.get("commands"), list) else [],
    }

# ── Display results (persists across reruns via session_state) ─────────────
if st.session_state.results:
    r = st.session_state.results

    st.subheader("Model output (raw)")
    st.code(r["raw"])
    st.write("**Explanation:**", r["explanation"])

    if not r["commands"]:
        st.warning("No commands suggested.")
    else:
        st.subheader("Policy decisions")
        for i, cmd in enumerate(r["commands"], start=1):
            st.code(cmd, language="bash")
            d = evaluate(cmd)
            if d.allowed:
                st.success(f"ALLOW (risk {d.risk}) — {d.reason}")
                if st.button(f"▶ Run #{i}", key=f"run_{i}"):
                    st.session_state.cmd_outputs[i] = run_cmd(cmd)
                # Show output if we have it
                if i in st.session_state.cmd_outputs:
                    st.text_area(f"Output of #{i}", st.session_state.cmd_outputs[i], height=160, key=f"out_{i}")
            else:
                st.error(f"BLOCK (risk {d.risk}) — {d.reason}")
                for s in d.safer:
                    st.write(f"- {s}")