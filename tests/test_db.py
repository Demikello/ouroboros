
from pathlib import Path
from collection_agent import db

def test_db_roundtrip(tmp_path: Path):
    p = tmp_path / "c.db"
    db.init_db(p)
    db.create_case(p, {
        "case_id": "CASE_X",
        "debtor_name": "Test",
        "debtor_segment": "retail",
        "locale": "en-US",
        "timezone": "Europe/Amsterdam",
        "account_ref": "ACCT_1",
        "product_type": "loan",
        "principal_amount": 1000,
        "currency": "EUR",
        "days_past_due": 30,
        "risk_flags": [],
        "vulnerability_flags": [],
        "preferred_channels": ["email"],
        "do_not_contact": {},
    })
    c = db.get_case(p, "CASE_X")
    assert c and c["debtor_name"] == "Test"
