from __future__ import annotations
import random
import string
from typing import Any, Dict, List

def _rand_id(prefix: str, n: int = 8) -> str:
    return prefix + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(n))

def generate_synthetic_cases(count: int) -> List[Dict[str, Any]]:
    out = []
    for i in range(int(count)):
        dpd = random.choice([5, 15, 30, 45, 60, 90])
        out.append({
            "case_id": _rand_id("CASE_"),
            "debtor_name": f"Test Debtor {i+1}",
            "debtor_segment": "retail",
            "locale": "en-US",
            "timezone": "Europe/Amsterdam",
            "account_ref": _rand_id("ACCT_", 6),
            "product_type": random.choice(["loan", "credit_card"]),
            "principal_amount": float(random.choice([250, 700, 1200, 3000, 5000])),
            "currency": "EUR",
            "days_past_due": dpd,
            "risk_flags": (["hardship"] if dpd >= 60 and random.random() < 0.3 else []),
            "vulnerability_flags": [],
            "preferred_channels": ["email"],
            "do_not_contact": {},
        })
    return out
