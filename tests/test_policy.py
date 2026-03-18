
from collection_agent import policy as p

def test_banned_content():
    bad, patterns = p.contains_banned_content("You will be arrested if you don't pay")
    assert bad
    assert len(patterns) >= 1

def test_escalation_dispute():
    case = {"risk_flags": [], "vulnerability_flags": []}
    e = p.escalation_check(case, inbound_text="This is not my debt")
    assert e.should_escalate
