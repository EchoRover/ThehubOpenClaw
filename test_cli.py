import os
import shutil
import subprocess
import uuid
import sys

OPENCLAW_AGENT = os.environ.get("OPENCLAW_AGENT", "main")

prompt = '''I need a command to list all files in the current directory.
Respond IMMEDIATELY with ONLY valid JSON describing the command. No greetings or pleasantries.
Format:
{
  "explanation": "Brief explanation",
  "commands": ["command_1"]
}
'''

session_id = f"copilot-{uuid.uuid4().hex[:8]}"
openclaw_bin = shutil.which("openclaw")

cmd = [
    openclaw_bin,
    "agent",
    "--local",
    "--agent", OPENCLAW_AGENT,
    "--session-id", session_id,
    "--message", prompt,
    "--json"
]

try:
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print("--- STDOUT ---")
    print(result.stdout)
except Exception as e:
    print(f"ERROR: {e}")
