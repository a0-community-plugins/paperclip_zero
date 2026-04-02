from __future__ import annotations

from helpers.api import ApiHandler, Request, Response

from usr.plugins.paperclip_zero.helpers import runtime


class Runs(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        service = runtime.create_service()
        run_id = str(input.get("run_id", "")).strip()
        if run_id:
            run = service.get_run(run_id)
            return {"success": run is not None, "run": run, "error": None if run else "Run not found"}
        state = service.get_dashboard_state()
        return {"success": True, "runs": state["runs"]}
