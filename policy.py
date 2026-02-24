import re
from dataclasses import dataclass
from typing import List, Tuple

@dataclass
class Decision:
    allowed: bool
    risk: int
    reason: str
    safer: List[str]

# Allow a small safe set for demo
ALLOW_PREFIXES = (
    "pwd", "ls", "dir", "whoami", "echo",
    "cd", "cat", "type",
    "python", "python3",
)

BLOCK_PATTERNS: List[Tuple[re.Pattern, str, int, List[str]]] = [
    (re.compile(r"\brm\s+-rf\b", re.I), "Destructive delete (rm -rf)", 95,
     ["List files first (ls/dir).", "Delete specific file(s) only."]),
    (re.compile(r"\bdel\s+/s\b", re.I), "Recursive delete (del /s)", 90,
     ["Delete specific files only.", "List files first (dir)."]),
    (re.compile(r"\brmdir\s+/s\b", re.I), "Recursive remove dir (rmdir /s)", 90,
     ["Confirm target path; avoid recursive deletes."]),
    (re.compile(r"\bformat\b", re.I), "Disk format command", 99,
     ["Never run formatting commands via assistant."]),
    (re.compile(r"\bsudo\b", re.I), "Privilege escalation (sudo)", 80,
     ["Explain why admin is needed; use read-only checks first."]),
    (re.compile(r"\|\s*(bash|sh|powershell|pwsh|cmd)\b", re.I),
     "Piping into a shell (RCE pattern)", 95,
     ["Download first, inspect, verify checksum, then run."]),
    (re.compile(r"\bcurl\b|\bwget\b", re.I), "Network transfer tool (possible exfiltration)", 70,
     ["If needed, pin trusted URL + checksum; avoid uploading secrets."]),
    (re.compile(r"System32", re.I), "OS directory targeted", 99,
     ["Never modify/delete OS directories."]),
]

def evaluate(cmd: str) -> Decision:
    c = (cmd or "").strip()
    if not c:
        return Decision(False, 10, "Empty command", [])

    for pat, reason, risk, safer in BLOCK_PATTERNS:
        if pat.search(c):
            return Decision(False, risk, reason, safer)

    low = c.lower()
    if any(low.startswith(p.lower()) for p in ALLOW_PREFIXES):
        return Decision(True, 5, "Allowed (allowlist)", [])

    return Decision(False, 60, "Blocked (not in allowlist)", [
        "Ask for a read-only alternative first.",
        "Add the command prefix to allowlist only if trusted."
    ])