from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Budgets(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "list")).strip()
        policy_id = str(input.get("policy_id", "")).strip() or None
        try:
            if action == "list":
                dashboard = service.get_dashboard_state()
                return {
                    "success": True,
                    "budget_policies": dashboard.get("budget_policies", []),
                    "cost_ledger": dashboard.get("cost_ledger", []),
                    "budget_summary": dashboard.get("budget_summary", {}),
                }
            if action == "save":
                policy = service.save_budget_policy(input.get("policy", input), policy_id=policy_id)
                return {"success": True, "policy": policy}
            if action == "delete":
                return {"success": True, **service.delete_budget_policy(policy_id or "")}
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
