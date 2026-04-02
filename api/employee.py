from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Employee(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "create")).strip()
        employee_id = str(input.get("employee_id", "")).strip()
        try:
            if action == "create":
                result = service.request_employee_creation(input.get("employee", input))
                return {"success": True, **result}
            if action == "update":
                employee = service.update_employee(employee_id, input.get("employee", input))
                return {"success": True, "employee": employee}
            if action == "delete":
                return {"success": True, **service.delete_employee(employee_id)}
            if action == "reorder":
                employees = service.reorder_employees(input.get("employee_ids", []))
                return {"success": True, "employees": employees}
            if action == "pause":
                return {"success": True, "employee": service.pause_employee(employee_id)}
            if action == "resume":
                return {"success": True, "employee": service.resume_employee(employee_id)}
            if action == "invoke":
                return {"success": True, **service.invoke_employee(employee_id)}
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
