from __future__ import annotations

import json
from pathlib import Path
from typing import List

from ouroboros.tools.registry import ToolContext, ToolEntry
from collection_agent import db as cdb
from collection_agent import templates as ctpl
from collection_agent import policy as cpol
from collection_agent import simulate as csim

def _db_path(ctx: ToolContext) -> Path:
    return (ctx.drive_root / "collections" / "collections.db").resolve()

def _collections_init_db(ctx: ToolContext, **kwargs) -> str:
    cdb.init_db(_db_path(ctx))
    return "OK: collections.db initialized"

def _collections_seed_synthetic(ctx: ToolContext, count: int = 10, **kwargs) -> str:
    path = _db_path(ctx)
    cdb.init_db(path)
    cases = csim.generate_synthetic_cases(int(count))
    for case in cases:
        cdb.create_case(path, case)
    return json.dumps({"seeded": len(cases)}, ensure_ascii=False)

def _collections_list_cases(ctx: ToolContext, status: str = "", limit: int = 25, **kwargs) -> str:
    cases = cdb.list_cases(_db_path(ctx), status=status or None, limit=int(limit))
    return json.dumps({"cases": cases}, ensure_ascii=False, indent=2)

def _collections_get_case(ctx: ToolContext, case_id: str, **kwargs) -> str:
    case = cdb.get_case(_db_path(ctx), case_id)
    return json.dumps({"case": case}, ensure_ascii=False, indent=2)

def _collections_set_status(ctx: ToolContext, case_id: str, status: str, **kwargs) -> str:
    cdb.set_case_status(_db_path(ctx), case_id, status)
    return "OK"

def _collections_opt_out(ctx: ToolContext, case_id: str, channel: str, opt_out: bool = True, **kwargs) -> str:
    cdb.set_opt_out(_db_path(ctx), case_id, channel, bool(opt_out))
    return "OK"

def _collections_render_template(ctx: ToolContext, template_id: str, vars_json: str, **kwargs) -> str:
    vars_dict = json.loads(vars_json)
    text = ctpl.render(template_id, vars_dict)
    banned, matches = cpol.contains_banned_content(text)
    if banned:
        return json.dumps({"error": "banned_content", "matches": matches}, ensure_ascii=False)
    return json.dumps({"text": text}, ensure_ascii=False, indent=2)

def _collections_create_draft(ctx: ToolContext, case_id: str, channel: str, purpose: str, draft_text: str, **kwargs) -> str:
    case = cdb.get_case(_db_path(ctx), case_id)
    if not case:
        return json.dumps({"error": "case_not_found"}, ensure_ascii=False)
    if cpol.channel_opted_out(case, channel):
        return json.dumps({"error": "opted_out"}, ensure_ascii=False)
    banned, matches = cpol.contains_banned_content(draft_text)
    if banned:
        return json.dumps({"error": "banned_content", "matches": matches}, ensure_ascii=False)
    draft_id = cdb.create_draft(_db_path(ctx), case_id, channel, purpose, draft_text)
    cdb.add_contact(_db_path(ctx), case_id, channel, "outbound_draft", "other", draft_text, {"draft_id": draft_id})
    return json.dumps({"draft_id": draft_id, "status": "pending"}, ensure_ascii=False)

def get_tools() -> List[ToolEntry]:
    return [
        ToolEntry("collections_init_db", {
            "name": "collections_init_db",
            "description": "Initialize collections SQLite database",
            "parameters": {"type": "object", "properties": {}, "required": []},
        }, _collections_init_db),

        ToolEntry("collections_seed_synthetic", {
            "name": "collections_seed_synthetic",
            "description": "Insert synthetic test cases",
            "parameters": {"type": "object", "properties": {"count": {"type": "integer"}}, "required": ["count"]},
        }, _collections_seed_synthetic),

        ToolEntry("collections_list_cases", {
            "name": "collections_list_cases",
            "description": "List cases",
            "parameters": {"type": "object", "properties": {"status": {"type": "string"}, "limit": {"type": "integer"}}, "required": []},
        }, _collections_list_cases),

        ToolEntry("collections_get_case", {
            "name": "collections_get_case",
            "description": "Get case by id",
            "parameters": {"type": "object", "properties": {"case_id": {"type": "string"}}, "required": ["case_id"]},
        }, _collections_get_case),

        ToolEntry("collections_set_status", {
            "name": "collections_set_status",
            "description": "Update case status",
            "parameters": {"type": "object", "properties": {"case_id": {"type": "string"}, "status": {"type": "string"}}, "required": ["case_id", "status"]},
        }, _collections_set_status),

        ToolEntry("collections_opt_out", {
            "name": "collections_opt_out",
            "description": "Set channel opt-out",
            "parameters": {"type": "object", "properties": {"case_id": {"type": "string"}, "channel": {"type": "string"}, "opt_out": {"type": "boolean"}}, "required": ["case_id", "channel"]},
        }, _collections_opt_out),

        ToolEntry("collections_render_template", {
            "name": "collections_render_template",
            "description": "Render a template",
            "parameters": {"type": "object", "properties": {"template_id": {"type": "string"}, "vars_json": {"type": "string"}}, "required": ["template_id", "vars_json"]},
        }, _collections_render_template),

        ToolEntry("collections_create_draft", {
            "name": "collections_create_draft",
            "description": "Store draft in DB",
            "parameters": {"type": "object", "properties": {
                "case_id": {"type": "string"},
                "channel": {"type": "string"},
                "purpose": {"type": "string"},
                "draft_text": {"type": "string"}
            }, "required": ["case_id", "channel", "purpose", "draft_text"]},
        }, _collections_create_draft),
    ]
