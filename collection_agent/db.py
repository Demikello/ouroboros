from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA_SQL = '''
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS cases (
  case_id TEXT PRIMARY KEY,
  created_ts INTEGER NOT NULL,
  updated_ts INTEGER NOT NULL,
  debtor_name TEXT NOT NULL,
  debtor_segment TEXT NOT NULL,
  locale TEXT NOT NULL,
  timezone TEXT NOT NULL,
  account_ref TEXT NOT NULL,
  product_type TEXT NOT NULL,
  principal_amount REAL NOT NULL,
  currency TEXT NOT NULL,
  days_past_due INTEGER NOT NULL,
  status TEXT NOT NULL,
  risk_flags_json TEXT NOT NULL,
  vulnerability_flags_json TEXT NOT NULL,
  preferred_channels_json TEXT NOT NULL,
  do_not_contact_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contacts (
  contact_id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id TEXT NOT NULL,
  ts INTEGER NOT NULL,
  channel TEXT NOT NULL,
  direction TEXT NOT NULL,
  outcome TEXT NOT NULL,
  content TEXT NOT NULL,
  meta_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS drafts (
  draft_id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id TEXT NOT NULL,
  ts INTEGER NOT NULL,
  channel TEXT NOT NULL,
  purpose TEXT NOT NULL,
  draft_text TEXT NOT NULL,
  status TEXT NOT NULL,
  approved_by TEXT,
  approved_ts INTEGER
);
'''

def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()

def now_ts() -> int:
    return int(time.time())

def _j(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)

def create_case(db_path: Path, case: Dict[str, Any]) -> None:
    conn = connect(db_path)
    try:
        ts = now_ts()
        case = dict(case)
        conn.execute(
            '''INSERT INTO cases (
                case_id, created_ts, updated_ts, debtor_name, debtor_segment, locale, timezone,
                account_ref, product_type, principal_amount, currency, days_past_due,
                status, risk_flags_json, vulnerability_flags_json, preferred_channels_json, do_not_contact_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (
                case["case_id"], ts, ts, case["debtor_name"], case["debtor_segment"], case["locale"], case["timezone"],
                case["account_ref"], case["product_type"], float(case["principal_amount"]), case["currency"], int(case["days_past_due"]),
                case.get("status", "new"),
                _j(case.get("risk_flags", [])),
                _j(case.get("vulnerability_flags", [])),
                _j(case.get("preferred_channels", ["email"])),
                _j(case.get("do_not_contact", {}))
            )
        )
        conn.commit()
    finally:
        conn.close()

def get_case(db_path: Path, case_id: str) -> Optional[Dict[str, Any]]:
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["risk_flags"] = json.loads(d.pop("risk_flags_json") or "[]")
        d["vulnerability_flags"] = json.loads(d.pop("vulnerability_flags_json") or "[]")
        d["preferred_channels"] = json.loads(d.pop("preferred_channels_json") or "[]")
        d["do_not_contact"] = json.loads(d.pop("do_not_contact_json") or "{}")
        return d
    finally:
        conn.close()

def list_cases(db_path: Path, status: Optional[str] = None, limit: int = 25) -> List[Dict[str, Any]]:
    conn = connect(db_path)
    try:
        if status:
            rows = conn.execute(
                "SELECT case_id, debtor_name, days_past_due, status, updated_ts FROM cases WHERE status=? ORDER BY updated_ts DESC LIMIT ?",
                (status, int(limit))
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT case_id, debtor_name, days_past_due, status, updated_ts FROM cases ORDER BY updated_ts DESC LIMIT ?",
                (int(limit),)
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def add_contact(db_path: Path, case_id: str, channel: str, direction: str, outcome: str, content: str, meta: Dict[str, Any]) -> None:
    conn = connect(db_path)
    try:
        ts = now_ts()
        conn.execute(
            "INSERT INTO contacts(case_id, ts, channel, direction, outcome, content, meta_json) VALUES (?,?,?,?,?,?,?)",
            (case_id, ts, channel, direction, outcome, content, _j(meta))
        )
        conn.execute("UPDATE cases SET updated_ts=? WHERE case_id=?", (ts, case_id))
        conn.commit()
    finally:
        conn.close()

def create_draft(db_path: Path, case_id: str, channel: str, purpose: str, draft_text: str) -> int:
    conn = connect(db_path)
    try:
        ts = now_ts()
        cur = conn.execute(
            "INSERT INTO drafts(case_id, ts, channel, purpose, draft_text, status) VALUES (?,?,?,?,?,?)",
            (case_id, ts, channel, purpose, draft_text, "pending")
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def set_case_status(db_path: Path, case_id: str, status: str) -> None:
    conn = connect(db_path)
    try:
        ts = now_ts()
        conn.execute("UPDATE cases SET status=?, updated_ts=? WHERE case_id=?", (status, ts, case_id))
        conn.commit()
    finally:
        conn.close()

def set_opt_out(db_path: Path, case_id: str, channel: str, opt_out: bool = True) -> None:
    case = get_case(db_path, case_id)
    if not case:
        return
    dnc = dict(case.get("do_not_contact") or {})
    dnc[channel] = bool(opt_out)
    conn = connect(db_path)
    try:
        ts = now_ts()
        conn.execute("UPDATE cases SET do_not_contact_json=?, updated_ts=? WHERE case_id=?",
                     (_j(dnc), ts, case_id))
        conn.commit()
    finally:
        conn.close()
