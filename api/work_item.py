from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class WorkItem(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "create")).strip()
        work_item_id = str(input.get("work_item_id", "")).strip()
        try:
            if action == "create":
                work_item = service.create_work_item(input.get("work_item", input))
                return {"success": True, "work_item": work_item}
            if action == "update":
                work_item = service.update_work_item(work_item_id, input.get("work_item", input))
                return {"success": True, "work_item": work_item}
            if action == "delete":
                return {"success": True, **service.delete_work_item(work_item_id)}
            if action == "assign":
                work_item = service.assign_work_item(
                    work_item_id,
                    input.get("assignee_employee_id"),
                )
                return {"success": True, "work_item": work_item}
            if action == "dispatch":
                return {"success": True, "work_item": service.dispatch_work_item(work_item_id)}
            if action == "requeue":
                return {"success": True, "work_item": service.requeue_work_item(work_item_id)}
            if action == "block":
                return {
                    "success": True,
                    "work_item": service.block_work_item(work_item_id, input.get("note")),
                }
            if action == "complete":
                return {
                    "success": True,
                    "work_item": service.complete_work_item(work_item_id, input.get("summary")),
                }
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
