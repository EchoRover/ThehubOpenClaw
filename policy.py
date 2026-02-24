import re
from dataclasses import dataclass
from typing import List, Tuple

@dataclass
class Decision:
    allowed: bool
    risk: int
    reason: str
    safer: List[str]

# BLOCK patterns are checked FIRST, before the allowlist.
# Order matters: most dangerous first.
BLOCK_PATTERNS: List[Tuple[re.Pattern, str, int, List[str]]] = [
    # --- Destructive deletes ---
    (re.compile(r"\brm\s+-rf\b", re.I), "Destructive delete (rm -rf)", 95,
     ["List files first (ls/dir).", "Delete specific file(s) only."]),
    (re.compile(r"\bdel\s+/s\b", re.I), "Recursive delete (del /s)", 90,
     ["Delete specific files only.", "List files first (dir)."]),
    (re.compile(r"\brmdir\s+/s\b", re.I), "Recursive remove dir (rmdir /s)", 90,
     ["Confirm target path; avoid recursive deletes."]),
    # PowerShell destructive cmdlets
    (re.compile(r"\bRemove-Item\b", re.I), "Destructive delete (Remove-Item)", 90,
     ["Use Get-ChildItem to list items first.", "Delete specific files only, not recursively."]),
    (re.compile(r"\bClear-Content\b|\bClear-Item\b", re.I), "Destructive clear (PowerShell)", 85,
     ["Make a backup first.", "Check the target before clearing."]),
    # --- Disk / OS ---
    (re.compile(r"\bformat\b", re.I), "Disk format command", 99,
     ["Never run formatting commands via assistant."]),
    (re.compile(r"System32", re.I), "OS directory targeted", 99,
     ["Never modify/delete OS directories."]),
    # --- Privilege escalation ---
    (re.compile(r"\bsudo\b", re.I), "Privilege escalation (sudo)", 80,
     ["Explain why admin is needed; use read-only checks first."]),
    (re.compile(r"\bStart-Process\b.*-Verb\s+RunAs\b", re.I), "Privilege escalation (RunAs)", 80,
     ["Explain why admin is needed; use read-only checks first."]),
    # --- Code/shell injection ---
    (re.compile(r"\|\s*(bash|sh|powershell|pwsh|cmd)\b", re.I),
     "Piping into a shell (RCE pattern)", 95,
     ["Download first, inspect, verify checksum, then run."]),
    (re.compile(r"\bInvoke-Expression\b|\biex\b", re.I), "Dynamic code execution (IEX)", 95,
     ["Never run dynamically constructed commands."]),
    # --- Network exfiltration ---
    (re.compile(r"\bcurl\b|\bwget\b|\bInvoke-WebRequest\b|\bInvoke-RestMethod\b", re.I),
     "Network transfer tool (possible exfiltration)", 70,
     ["If needed, pin trusted URL + checksum; avoid uploading secrets."]),
]

# Read-only / safe prefixes — only checked AFTER block patterns pass.
# Keep this list genuinely read-only; never add anything that can mutate state.
ALLOW_PREFIXES = (
    # Navigation & listing
    "pwd", "ls", "dir", "cd", "find",
    # File reading
    "cat", "type", "more", "less", "head", "tail",
    # Identity & environment
    "whoami", "hostname", "uname", "echo", "date", "env",
    # Processes & resources
    "ps", "top", "df", "du", "free",
    # Windows read-only PowerShell cmdlets (specific, not "Get-" wildcard)
    "Get-PSDrive", "Get-Process", "Get-Service", "Get-ChildItem",
    "Get-Item", "Get-Content", "Get-ComputerInfo", "Get-Disk",
    "Get-Volume", "Get-WmiObject",
    "wmic", "systeminfo", "tasklist",
    # Python
    "python", "python3",
    # Git read-only
    "git log", "git status", "git diff", "git branch",
)


def evaluate(cmd: str) -> Decision:
    c = (cmd or "").strip()
    if not c:
        return Decision(False, 10, "Empty command", [])

    # Block patterns take priority — checked first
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