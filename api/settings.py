from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Settings(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        action = str(input.get("action", "get")).strip()
        try:
            if action == "get":
                return {"success": True, "settings": service.get_settings()}
            if action == "save":
                return {
                    "success": True,
                    "settings": service.save_settings(input.get("settings", {})),
                }
            raise ValueError(f"Unknown action: {action}")
        except Exception as exc:
            return {"success": False, "error": str(exc)}
