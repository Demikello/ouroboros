from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

BANNED_PATTERNS = [
    r"\barrest(?:ed)?\b",
    r"\bimprison(?:ed)?\b",
    r"\bjail(?:ed)?\b",
    r"\byou will be sued tomorrow\b",
    r"\bpolice\b",
]

def contains_banned_content(text: str) -> Tuple[bool, List[str]]:
    matched = []
    t = (text or "").lower()
    for pat in BANNED_PATTERNS:
        if re.search(pat, t):
            matched.append(pat)
    return (len(matched) > 0, matched)

@dataclass
class Escalation:
    should_escalate: bool
    reason: str

def escalation_check(case: Dict, inbound_text: str = "") -> Escalation:
    flags = set((case.get("risk_flags") or []) + (case.get("vulnerability_flags") or []))
    inbound = (inbound_text or "").lower()

    if "hardship" in flags or "vulnerable" in flags:
        return Escalation(True, "Hardship/vulnerability")
    if "dispute" in flags or "not my debt" in inbound or "dispute" in inbound:
        return Escalation(True, "Debt dispute")
    return Escalation(False, "")

def channel_opted_out(case: Dict, channel: str) -> bool:
    return bool((case.get("do_not_contact") or {}).get(channel))
