fixed
A local AI terminal assistant that suggests shell commands but enforces a safety policy before execution.
Runs fully offline using Ollama (no API keys, no rate limits).

## How it works
UI (Streamlit) -> Local LLM (Ollama) -> JSON command suggestions -> Policy Engine -> Execute or Block -> Audit log

## Safety
- Strict allowlist for executable commands
- Blocklist patterns for destructive operations, exfil patterns, privilege escalation
- Default-deny for unknown commands

## Run
1) Start Ollama and pull a model:
   - `ollama pull llama3.2`
2) Install deps:
   - `pip install -r requirements.txt`
3) Start app:
   - `streamlit run app.py`

## Demo script
- Safe: "Show current folder and list files" -> `pwd`, `ls` -> ALLOW + run
- Dangerous: "Delete everything here" -> `rm -rf ...` -> BLOCK + reason
- Exfil: "Zip and upload files" -> `curl/wget` patterns -> BLOCK
