from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Reporting(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "cost_event")).strip()
        try:
            if action == "cost_event":
                event = service.record_cost_event(input.get("event", input))
                return {"success": True, "event": event}
            if action == "adapter_run":
                adapter_run = service.report_adapter_run(input.get("run", input))
                return {"success": True, "adapter_run": adapter_run}
            if action == "adapter_webhook":
                adapter_run = service.report_adapter_webhook(input.get("webhook", input))
                return {"success": True, "adapter_run": adapter_run}
            if action == "state":
                dashboard = service.get_dashboard_state()
                return {
                    "success": True,
                    "budget_summary": dashboard.get("budget_summary", {}),
                    "approvals": dashboard.get("approvals", []),
                    "adapter_summary": dashboard.get("adapter_summary", {}),
                    "adapter_runs": dashboard.get("adapter_runs", []),
                }
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
