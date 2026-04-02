from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Governance(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "list")).strip()
        rule_id = str(input.get("rule_id", "")).strip() or None
        try:
            if action == "list":
                return {
                    "success": True,
                    "governance_rules": service.get_dashboard_state().get("governance_rules", []),
                }
            if action == "save":
                rule = service.save_governance_rule(input.get("rule", input), rule_id=rule_id)
                return {"success": True, "rule": rule}
            if action == "delete":
                return {"success": True, **service.delete_governance_rule(rule_id or "")}
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
