from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Adapters(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "list")).strip()
        adapter_id = str(input.get("adapter_id", "")).strip() or None
        try:
            if action == "list":
                dashboard = service.get_dashboard_state()
                return {
                    "success": True,
                    "adapters": dashboard.get("adapters", []),
                    "adapter_runs": dashboard.get("adapter_runs", []),
                    "adapter_summary": dashboard.get("adapter_summary", {}),
                    "adapter_type_options": dashboard.get("adapter_type_options", []),
                }
            if action == "save":
                result = service.request_adapter_save(input.get("adapter", input), adapter_id=adapter_id)
                return {"success": True, **result}
            if action == "validate":
                report = service.validate_adapter_config(
                    input.get("adapter", input),
                    adapter_id=adapter_id,
                )
                return {"success": True, "report": report}
            if action == "delete":
                return {"success": True, **service.delete_adapter(adapter_id or "")}
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
