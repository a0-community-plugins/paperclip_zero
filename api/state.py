from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class State(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        return {
            "success": True,
            **service.get_dashboard_state(),
        }
