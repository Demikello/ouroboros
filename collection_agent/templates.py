from __future__ import annotations
from typing import Dict

TEMPLATES = {
    "first_contact_email": (
        "Subject: Account support request\n\n"
        "Hello {debtor_name},\n\n"
        "I’m reaching out from {creditor_name} about your account {account_ref}. "
        "We’d like to discuss possible resolution options in a manageable way.\n\n"
        "If you believe this is an error, please reply and we will review it. "
        "If you prefer no email contact, reply STOP.\n\n"
        "Regards,\n{agent_name}\n{team_name}"
    ),
    "reminder_email": (
        "Subject: Follow-up on your account\n\n"
        "Hello {debtor_name},\n\n"
        "Following up regarding your account {account_ref}. "
        "If needed, we can discuss support options or payment arrangements.\n\n"
        "Reply STOP to opt out of email contact.\n\n"
        "Regards,\n{agent_name}\n{team_name}"
    ),
}

def render(template_id: str, vars: Dict[str, str]) -> str:
    tpl = TEMPLATES[template_id]
    return tpl.format(**vars)
