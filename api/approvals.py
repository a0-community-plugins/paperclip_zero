from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Approvals(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "list")).strip()
        approval_id = str(input.get("approval_id", "")).strip()
        note = input.get("note")
        try:
            if action == "list":
                return {"success": True, "approvals": service.list_approvals()}
            if action == "approve":
                return {"success": True, **service.approve_approval(approval_id, note=note)}
            if action == "reject":
                return {"success": True, **service.reject_approval(approval_id, note=note)}
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
