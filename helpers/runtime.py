from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlparse
from uuid import uuid4

from usr.plugins.paperclip_zero.helpers.models import (
    AdapterDefinition,
    AdapterRun,
    ApprovalRecord,
    BudgetPolicy,
    CostLedgerEvent,
    EmployeeRecord,
    EmployeeSchedule,
    GovernanceRule,
    PaperclipSettings,
    PaperclipState,
    RunSnapshot,
    WorkItemRecord,
)

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PLUGIN_ROOT / "data"
STATE_FILE_NAME = "state.json"
LEGACY_DEFAULT_SYSTEM_PROMPT = (
    "Operate like Paperclip AI. Treat the assigned work item as the current mission, "
    "stay concise, leave a clear result summary, and preserve continuity across runs."
)

DEFAULT_SETTINGS = PaperclipSettings()

PRIORITY_ORDER = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}

OPEN_WORK_STATUSES = {"todo", "queued", "in_progress"}
TERMINAL_WORK_STATUSES = {"blocked", "done"}
DEFAULT_ROLE_OPTIONS = [
    "general",
    "ceo",
    "cto",
    "coo",
    "cfo",
    "chief_of_staff",
    "director",
    "manager",
    "lead",
    "engineer",
    "researcher",
    "analyst",
    "operator",
    "product_manager",
    "designer",
    "qa",
    "sales",
    "marketing",
    "finance",
    "recruiter",
]
DEFAULT_ADAPTER_ID = "adapter_local_scheduler"
ADAPTER_TYPE_ALIASES = {
    "external_http": "http",
    "webhook": "http",
    "cursor": "cursor_cloud",
}
ADAPTER_TYPE_SPECS: dict[str, dict[str, Any]] = {
    "local_scheduler": {
        "label": "Local Scheduler",
        "execution_mode": "control_plane",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "control_plane_context",
        "status_delivery": "scheduler_state",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": False,
    },
    "http": {
        "label": "HTTP",
        "execution_mode": "remote_http",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "adapter_managed",
        "status_delivery": "phone_home",
        "session_continuity": "runtime_managed",
        "supports_resume": False,
        "supports_webhooks": True,
        "supports_polling": False,
        "supports_cost_reporting": False,
        "supports_session_persistence": False,
        "supports_skill_sync": False,
    },
    "process": {
        "label": "Process",
        "execution_mode": "local_process",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "prompt_or_env",
        "status_delivery": "stdout",
        "session_continuity": "fresh_per_run",
        "supports_resume": False,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": False,
        "supports_session_persistence": False,
        "supports_skill_sync": False,
    },
    "shell_process": {
        "label": "Shell Process",
        "execution_mode": "remote_process",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "runtime_managed",
        "status_delivery": "phone_home",
        "session_continuity": "runtime_managed",
        "supports_resume": False,
        "supports_webhooks": True,
        "supports_polling": False,
        "supports_cost_reporting": False,
        "supports_session_persistence": False,
        "supports_skill_sync": False,
    },
    "claude_local": {
        "label": "Claude Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "ephemeral",
        "skill_delivery_mode": "mounted_per_run",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "claude_code": {
        "label": "Claude Code",
        "execution_mode": "remote_api",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "fetch_on_demand",
        "status_delivery": "phone_home",
        "session_continuity": "runtime_managed",
        "supports_resume": True,
        "supports_webhooks": True,
        "supports_polling": True,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": False,
    },
    "codex_local": {
        "label": "Codex Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "openai_codex": {
        "label": "OpenAI Codex",
        "execution_mode": "remote_api",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "fetch_on_demand",
        "status_delivery": "phone_home",
        "session_continuity": "runtime_managed",
        "supports_resume": True,
        "supports_webhooks": True,
        "supports_polling": True,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": False,
    },
    "cursor_local": {
        "label": "Cursor Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "cursor_cloud": {
        "label": "Cursor Cloud",
        "execution_mode": "remote_api",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "fetch_on_demand",
        "status_delivery": "webhook_and_polling",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": True,
        "supports_polling": True,
        "supports_cost_reporting": False,
        "supports_session_persistence": True,
        "supports_skill_sync": False,
    },
    "gemini_local": {
        "label": "Gemini Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "opencode_local": {
        "label": "OpenCode Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "hermes_local": {
        "label": "Hermes Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "pi_local": {
        "label": "Pi Local",
        "execution_mode": "local_cli",
        "skill_sync_mode": "persistent",
        "skill_delivery_mode": "persistent_home_sync",
        "status_delivery": "stdout",
        "session_continuity": "persistent",
        "supports_resume": True,
        "supports_webhooks": False,
        "supports_polling": False,
        "supports_cost_reporting": True,
        "supports_session_persistence": True,
        "supports_skill_sync": True,
    },
    "openclaw_gateway": {
        "label": "OpenClaw Gateway",
        "execution_mode": "remote_gateway",
        "skill_sync_mode": "unsupported",
        "skill_delivery_mode": "gateway_managed",
        "status_delivery": "phone_home",
        "session_continuity": "runtime_managed",
        "supports_resume": True,
        "supports_webhooks": True,
        "supports_polling": True,
        "supports_cost_reporting": False,
        "supports_session_persistence": True,
        "supports_skill_sync": False,
    },
}
DEFAULT_ADAPTER_TYPES = list(ADAPTER_TYPE_SPECS.keys())


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


def shorten(text: str | None, limit: int = 240) -> str | None:
    if text is None:
        return None
    compact = " ".join(text.strip().split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."


def optional_text(value: Any) -> str | None:
    text = str(value or "").strip()
    return text or None


def humanize_token(value: str | None) -> str:
    return str(value or "").replace("_", " ").strip().title() or "Unknown"


def canonical_adapter_type(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return "http"
    return ADAPTER_TYPE_ALIASES.get(raw, raw)


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def integer_value(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    return int(value)


def float_value(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    return float(value)


class SchedulerBackend(Protocol):
    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        ...

    def update_task(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        ...

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        ...

    def run_task(self, task_id: str) -> dict[str, Any]:
        ...

    def delete_task(self, task_id: str) -> None:
        ...


def _await(awaitable):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(awaitable)
    return loop.run_until_complete(awaitable)


class AgentZeroSchedulerBackend:
    def create_task(self, payload: dict[str, Any]) -> dict[str, Any]:
        from helpers.task_scheduler import AdHocTask, ScheduledTask, TaskSchedule, TaskScheduler, TaskState

        scheduler = TaskScheduler.get()
        _await(scheduler.reload())
        task_type = payload.get("type", "adhoc")
        if task_type == "scheduled":
            task = ScheduledTask.create(
                name=payload["name"],
                system_prompt=payload.get("system_prompt", ""),
                prompt=payload.get("prompt", ""),
                schedule=TaskSchedule(**payload.get("schedule", {})),
                attachments=payload.get("attachments", []),
                context_id=payload.get("context_id"),
                project_name=payload.get("project_name"),
            )
        else:
            task = AdHocTask.create(
                name=payload["name"],
                system_prompt=payload.get("system_prompt", ""),
                prompt=payload.get("prompt", ""),
                token=new_id("token"),
                attachments=payload.get("attachments", []),
                context_id=payload.get("context_id"),
                project_name=payload.get("project_name"),
            )
        _await(scheduler.add_task(task))
        if payload.get("state") == "disabled":
            _await(scheduler.update_task(task.uuid, state=TaskState.DISABLED))
        serialized = scheduler.serialize_task(task.uuid)
        return serialized or {}

    def update_task(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        from helpers.task_scheduler import TaskScheduler, TaskState

        scheduler = TaskScheduler.get()
        _await(scheduler.reload())
        update_payload = dict(payload)
        if "state" in update_payload:
            state_value = update_payload["state"]
            if isinstance(state_value, str):
                update_payload["state"] = TaskState(state_value)
        updated = _await(scheduler.update_task(task_id, **update_payload))
        return scheduler.serialize_task(task_id) or (updated.model_dump() if updated else {})

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        from helpers.task_scheduler import TaskScheduler

        scheduler = TaskScheduler.get()
        _await(scheduler.reload())
        return scheduler.serialize_task(task_id)

    def run_task(self, task_id: str) -> dict[str, Any]:
        from helpers.task_scheduler import TaskScheduler

        scheduler = TaskScheduler.get()
        _await(scheduler.reload())
        _await(scheduler.run_task_by_uuid(task_id))
        return scheduler.serialize_task(task_id) or {}

    def delete_task(self, task_id: str) -> None:
        from helpers.task_scheduler import TaskScheduler

        scheduler = TaskScheduler.get()
        _await(scheduler.reload())
        _await(scheduler.remove_task_by_uuid(task_id))


class RuntimeService:
    def __init__(
        self,
        base_dir: Path | str | None = None,
        scheduler_backend: SchedulerBackend | None = None,
    ) -> None:
        self.base_dir = Path(base_dir or DEFAULT_DATA_DIR)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.base_dir / STATE_FILE_NAME
        self.scheduler_backend = scheduler_backend or AgentZeroSchedulerBackend()

    def _create_default_state(self) -> PaperclipState:
        state = PaperclipState(settings=DEFAULT_SETTINGS.model_copy(deep=True))
        self._ensure_governance_rules(state)
        self._ensure_adapters(state)
        self._normalize_org_relationships(state)
        self._normalize_governance_rule_scopes(state)
        self._normalize_adapter_registry(state)
        self.save_state_model(state)
        return state

    def load_state_model(self) -> PaperclipState:
        if not self.state_path.exists():
            return self._create_default_state()
        text = self.state_path.read_text()
        if not text.strip():
            return self._create_default_state()
        state = PaperclipState.model_validate_json(text)
        changed = False
        if state.settings.default_system_prompt == LEGACY_DEFAULT_SYSTEM_PROMPT:
            state.settings.default_system_prompt = DEFAULT_SETTINGS.default_system_prompt
            changed = True
        if self._ensure_governance_rules(state):
            changed = True
        if self._ensure_adapters(state):
            changed = True
        if self._normalize_org_relationships(state):
            changed = True
        if self._normalize_governance_rule_scopes(state):
            changed = True
        if self._normalize_adapter_registry(state):
            changed = True
        if changed:
            self.save_state_model(state)
        return state

    def save_state_model(self, state: PaperclipState) -> None:
        self.state_path.write_text(state.model_dump_json(indent=2))

    def _find_employee(self, state: PaperclipState, employee_id: str) -> EmployeeRecord:
        for employee in state.employees:
            if employee.id == employee_id:
                return employee
        raise ValueError(f"Employee not found: {employee_id}")

    def _normalize_governance_scope_id(self, scope_type: str, scope_id: str | None) -> str | None:
        if scope_type == "adapter":
            return optional_text(canonical_adapter_type(scope_id))
        return optional_text(scope_id)

    def _normalize_governance_rule_scopes(self, state: PaperclipState) -> bool:
        changed = False
        for rule in state.governance_rules:
            normalized_scope_id = self._normalize_governance_scope_id(rule.scope_type, rule.scope_id)
            if rule.scope_id != normalized_scope_id:
                rule.scope_id = normalized_scope_id
                changed = True
        return changed

    def _normalize_adapter_config(
        self,
        adapter_type: str,
        config: dict[str, Any] | None,
    ) -> dict[str, Any]:
        normalized = dict(config or {})
        if adapter_type == "http":
            endpoint = optional_text(normalized.pop("endpoint", None))
            if endpoint and not optional_text(normalized.get("url")):
                normalized["url"] = endpoint
        if "env" in normalized and not isinstance(normalized.get("env"), dict):
            normalized["env"] = {}
        if "headers" in normalized and not isinstance(normalized.get("headers"), dict):
            normalized["headers"] = {}
        return normalized

    def _normalize_adapter_registry(self, state: PaperclipState) -> bool:
        changed = False
        for adapter in state.adapters:
            normalized_type = canonical_adapter_type(adapter.type)
            normalized_config = self._normalize_adapter_config(normalized_type, adapter.config)
            if adapter.type != normalized_type:
                adapter.type = normalized_type
                changed = True
            if adapter.config != normalized_config:
                adapter.config = normalized_config
                changed = True
        return changed

    def _normalize_org_relationships(self, state: PaperclipState) -> bool:
        valid_employee_ids = {employee.id for employee in state.employees}
        changed = False
        for employee in state.employees:
            reports_to = optional_text(employee.reports_to)
            if not reports_to:
                if employee.reports_to is not None:
                    employee.reports_to = None
                    changed = True
                continue
            if reports_to == employee.id or reports_to not in valid_employee_ids:
                employee.reports_to = None
                changed = True
                continue
            if employee.reports_to != reports_to:
                employee.reports_to = reports_to
                changed = True
        return changed

    def _find_work_item(self, state: PaperclipState, work_item_id: str) -> WorkItemRecord:
        for work_item in state.work_items:
            if work_item.id == work_item_id:
                return work_item
        raise ValueError(f"Work item not found: {work_item_id}")

    def _find_approval(self, state: PaperclipState, approval_id: str) -> ApprovalRecord:
        for approval in state.approvals:
            if approval.id == approval_id:
                return approval
        raise ValueError(f"Approval not found: {approval_id}")

    def _create_approval(
        self,
        state: PaperclipState,
        approval_type: str,
        title: str,
        summary: str,
        payload: dict[str, Any] | None = None,
        *,
        requested_by: str = "user",
        rule_id: str | None = None,
        related_employee_id: str | None = None,
        related_work_item_id: str | None = None,
    ) -> ApprovalRecord:
        timestamp = now_iso()
        approval = ApprovalRecord(
            id=new_id("approval"),
            type=approval_type,
            status="pending",
            requested_by=requested_by,
            title=title,
            summary=summary,
            payload=dict(payload or {}),
            rule_id=rule_id,
            related_employee_id=related_employee_id,
            related_work_item_id=related_work_item_id,
            created_at=timestamp,
            updated_at=timestamp,
        )
        state.approvals.append(approval)
        return approval

    def _resolve_approval(
        self,
        approval: ApprovalRecord,
        status: str,
        note: str | None = None,
    ) -> None:
        timestamp = now_iso()
        approval.status = status
        approval.resolution_note = optional_text(note)
        approval.resolved_by = "board"
        approval.resolved_at = timestamp
        approval.updated_at = timestamp

    def _find_governance_rule(self, state: PaperclipState, rule_id: str) -> GovernanceRule:
        for rule in state.governance_rules:
            if rule.id == rule_id:
                return rule
        raise ValueError(f"Governance rule not found: {rule_id}")

    def _find_budget_policy(self, state: PaperclipState, policy_id: str) -> BudgetPolicy:
        for policy in state.budget_policies:
            if policy.id == policy_id:
                return policy
        raise ValueError(f"Budget policy not found: {policy_id}")

    def _find_adapter(self, state: PaperclipState, adapter_id: str) -> AdapterDefinition:
        for adapter in state.adapters:
            if adapter.id == adapter_id:
                return adapter
        raise ValueError(f"Adapter not found: {adapter_id}")

    def _find_adapter_run(
        self,
        state: PaperclipState,
        adapter_run_id: str | None = None,
        adapter_id: str | None = None,
        external_run_id: str | None = None,
        webhook_event_id: str | None = None,
    ) -> AdapterRun | None:
        for adapter_run in state.adapter_runs:
            if adapter_run_id and adapter_run.id == adapter_run_id:
                return adapter_run
            if webhook_event_id and adapter_run.webhook_event_id == webhook_event_id:
                return adapter_run
            if (
                adapter_id
                and external_run_id
                and adapter_run.adapter_id == adapter_id
                and adapter_run.external_run_id == external_run_id
            ):
                return adapter_run
        return None

    def _default_governance_rules(self) -> list[GovernanceRule]:
        timestamp = now_iso()
        return [
            GovernanceRule(
                id="rule_create_employee_requires_approval",
                action="create_employee",
                scope_type="global",
                effect="require_approval",
                conditions={},
                created_at=timestamp,
                updated_at=timestamp,
            )
        ]

    def _default_adapters(self) -> list[AdapterDefinition]:
        timestamp = now_iso()
        return [
            AdapterDefinition(
                id=DEFAULT_ADAPTER_ID,
                name="Agent Zero Scheduler",
                type="local_scheduler",
                enabled=True,
                config={},
                capabilities={**self._adapter_capabilities("local_scheduler"), "supports_cancel": True},
                created_at=timestamp,
                updated_at=timestamp,
            )
        ]

    def _ensure_governance_rules(self, state: PaperclipState) -> bool:
        if state.governance_rules:
            return False
        state.governance_rules = self._default_governance_rules()
        return True

    def _ensure_adapters(self, state: PaperclipState) -> bool:
        if any(adapter.id == DEFAULT_ADAPTER_ID for adapter in state.adapters):
            return False
        state.adapters = [*self._default_adapters(), *state.adapters]
        return True

    def _evaluate_governance_action(
        self,
        state: PaperclipState,
        action: str,
        scope_type: str = "global",
        scope_id: str | None = None,
    ) -> tuple[str, GovernanceRule | None]:
        self._ensure_governance_rules(state)
        normalized_scope_id = self._normalize_governance_scope_id(scope_type, scope_id)
        for rule in state.governance_rules:
            if rule.action != action:
                continue
            if rule.scope_type == "global":
                return rule.effect, rule
            rule_scope_id = self._normalize_governance_scope_id(rule.scope_type, rule.scope_id)
            if rule.scope_type == scope_type and (
                rule_scope_id is None or rule_scope_id == normalized_scope_id
            ):
                return rule.effect, rule
        return "allow", None

    def _build_role_options(self, state: PaperclipState) -> list[str]:
        seen: set[str] = set()
        options: list[str] = []
        for role in [*DEFAULT_ROLE_OPTIONS, *[employee.role for employee in state.employees]]:
            value = str(role or "").strip()
            if not value or value in seen:
                continue
            seen.add(value)
            options.append(value)
        return options

    def _build_project_options(self) -> list[dict[str, str]]:
        try:
            from helpers import projects

            items = projects.get_active_projects_list() or []
        except Exception:
            items = []
        return [
            {
                "value": str(item.get("name", "")),
                "label": str(item.get("title", "") or item.get("name", "")),
            }
            for item in items
            if item.get("name")
        ]

    def _build_agent_profile_options(self) -> list[dict[str, str]]:
        try:
            from helpers import subagents

            items = subagents.get_agents_list()
        except Exception:
            items = []
        if not items:
            return [{"value": "agent0", "label": "Agent Zero"}]
        options: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in items:
            value = str(getattr(item, "name", "") or "")
            label = str(getattr(item, "title", "") or value)
            if not value or value in seen:
                continue
            seen.add(value)
            options.append({"value": value, "label": label})
        if "agent0" not in seen:
            options.insert(0, {"value": "agent0", "label": "Agent Zero"})
        return options

    def _adapter_spec(self, adapter_type: str) -> dict[str, Any]:
        canonical_type = canonical_adapter_type(adapter_type)
        return ADAPTER_TYPE_SPECS.get(
            canonical_type,
            {
                "label": humanize_token(canonical_type),
                "execution_mode": "runtime_managed",
                "skill_sync_mode": "unsupported",
                "skill_delivery_mode": "adapter_managed",
                "status_delivery": "phone_home",
                "session_continuity": "runtime_managed",
                "supports_resume": False,
                "supports_webhooks": False,
                "supports_polling": False,
                "supports_cost_reporting": False,
                "supports_session_persistence": False,
                "supports_skill_sync": False,
            },
        )

    def _adapter_capabilities(self, adapter_type: str) -> dict[str, Any]:
        spec = self._adapter_spec(adapter_type)
        return {
            key: value
            for key, value in spec.items()
            if key.startswith("supports_")
        }

    def _adapter_auth_mode(self, adapter: AdapterDefinition) -> str:
        if optional_text(
            adapter.config.get("webhook_secret")
            or dict(adapter.config.get("env") or {}).get("CURSOR_WEBHOOK_SECRET")
        ):
            return "signed_webhook"
        if optional_text(adapter.config.get("webhook_token")):
            return "shared_token"
        return "none"

    def _adapter_signature_mode(self, adapter: AdapterDefinition) -> str:
        auth_mode = self._adapter_auth_mode(adapter)
        if auth_mode == "signed_webhook":
            return "hmac_sha256"
        if auth_mode == "shared_token":
            return "token_match"
        return "unsigned"

    def _latest_adapter_run_for_adapter(
        self,
        state: PaperclipState,
        adapter_id: str,
    ) -> AdapterRun | None:
        runs = [item for item in state.adapter_runs if item.adapter_id == adapter_id]
        if not runs:
            return None
        return max(
            runs,
            key=lambda item: item.last_heartbeat_at or item.finished_at or item.started_at or "",
        )

    def _adapter_view(self, state: PaperclipState, adapter: AdapterDefinition) -> dict[str, Any]:
        adapter_type = canonical_adapter_type(adapter.type)
        spec = self._adapter_spec(adapter_type)
        capabilities = {**self._adapter_capabilities(adapter_type), **dict(adapter.capabilities or {})}
        latest_run = self._latest_adapter_run_for_adapter(state, adapter.id)
        auth_mode = self._adapter_auth_mode(adapter)
        signature_mode = self._adapter_signature_mode(adapter)
        return {
            **adapter.model_dump(mode="json"),
            "type": adapter_type,
            "type_label": str(spec.get("label") or humanize_token(adapter_type)),
            "execution_mode": str(spec.get("execution_mode") or "runtime_managed"),
            "execution_mode_label": humanize_token(spec.get("execution_mode")),
            "skill_sync_mode": str(spec.get("skill_sync_mode") or "unsupported"),
            "skill_sync_mode_label": humanize_token(spec.get("skill_sync_mode")),
            "skill_delivery_mode": str(spec.get("skill_delivery_mode") or "adapter_managed"),
            "skill_delivery_mode_label": humanize_token(spec.get("skill_delivery_mode")),
            "status_delivery": str(spec.get("status_delivery") or "phone_home"),
            "status_delivery_label": humanize_token(spec.get("status_delivery")),
            "session_continuity": str(spec.get("session_continuity") or "runtime_managed"),
            "session_continuity_label": humanize_token(spec.get("session_continuity")),
            "auth_mode": auth_mode,
            "auth_mode_label": humanize_token(auth_mode),
            "signature_mode": signature_mode,
            "signature_mode_label": humanize_token(signature_mode),
            "latest_status_source": latest_run.status_source if latest_run else None,
            "latest_status_source_label": humanize_token(latest_run.status_source) if latest_run else "Unknown",
            "capabilities": capabilities,
        }

    def _adapter_run_view(self, adapter_run: AdapterRun) -> dict[str, Any]:
        return adapter_run.model_dump(mode="json")

    def _append_adapter_run_event(
        self,
        adapter_run: AdapterRun,
        *,
        occurred_at: str,
        state: str,
        raw_status: str | None,
        status_source: str | None,
        summary: str | None,
        error_excerpt: str | None,
        wake_reason: str | None,
        session_key: str | None,
        comment_id: str | None,
        approval_id: str | None,
        context_id: str | None,
        webhook_event_id: str | None,
    ) -> None:
        event = {
            "occurred_at": occurred_at,
            "state": state,
            "raw_status": raw_status,
            "status_source": status_source,
            "summary": summary,
            "error_excerpt": error_excerpt,
            "wake_reason": wake_reason,
            "session_key": session_key,
            "comment_id": comment_id,
            "approval_id": approval_id,
            "context_id": context_id,
            "webhook_event_id": webhook_event_id,
        }
        adapter_run.events.append(event)
        if len(adapter_run.events) > 24:
            adapter_run.events = adapter_run.events[-24:]

    def _remember_processed_webhook(self, state: PaperclipState, webhook_event_id: str) -> None:
        if webhook_event_id in state.processed_webhook_ids:
            return
        state.processed_webhook_ids.append(webhook_event_id)
        if len(state.processed_webhook_ids) > 256:
            state.processed_webhook_ids = state.processed_webhook_ids[-256:]

    def _build_adapter_type_options(self) -> list[dict[str, str]]:
        return [
            {"value": value, "label": str(self._adapter_spec(value).get("label") or humanize_token(value))}
            for value in DEFAULT_ADAPTER_TYPES
        ]

    def _valid_web_url(self, value: str | None) -> bool:
        text = optional_text(value)
        if not text:
            return False
        parsed = urlparse(text)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

    def _valid_repository_reference(self, value: str | None) -> bool:
        text = optional_text(value)
        if not text:
            return False
        if self._valid_web_url(text):
            return True
        parts = [part for part in text.split("/") if part]
        return len(parts) == 2

    def _non_negative_number(self, value: Any) -> bool:
        try:
            return float(value) >= 0
        except (TypeError, ValueError):
            return False

    def _positive_number(self, value: Any) -> bool:
        try:
            return float(value) > 0
        except (TypeError, ValueError):
            return False

    def _has_webhook_auth(self, config: dict[str, Any]) -> bool:
        token = optional_text(config.get("webhook_token"))
        secret = optional_text(config.get("webhook_secret"))
        env_secret = optional_text(dict(config.get("env") or {}).get("CURSOR_WEBHOOK_SECRET"))
        return any([token, secret, env_secret])

    def _validate_adapter_contract(
        self,
        adapter_type: str,
        config: dict[str, Any],
    ) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        cli_local_types = {
            "claude_local",
            "codex_local",
            "cursor_local",
            "gemini_local",
            "opencode_local",
            "hermes_local",
            "pi_local",
        }

        if adapter_type == "http":
            if not self._valid_web_url(config.get("url")):
                errors.append("HTTP adapters require a valid URL.")
            timeout_value = config.get("timeoutSec")
            if timeout_value not in (None, "") and not self._non_negative_number(timeout_value):
                errors.append("HTTP adapter timeout must be zero or greater.")
        elif adapter_type in {"openai_codex", "claude_code", "shell_process", "openclaw_gateway"}:
            if not self._has_webhook_auth(config):
                errors.append(
                    f"{humanize_token(adapter_type)} adapters require a webhook token or webhook secret for authenticated phone-home reporting."
                )
            timeout_value = config.get("timeoutSec")
            if timeout_value not in (None, "") and not self._non_negative_number(timeout_value):
                errors.append(f"{humanize_token(adapter_type)} timeout must be zero or greater.")
        elif adapter_type == "process":
            if not optional_text(config.get("command")):
                errors.append("Process adapters require a command.")
            cwd_value = optional_text(config.get("cwd"))
            if cwd_value and not Path(cwd_value).is_absolute():
                errors.append("Process adapter working directory must be absolute.")
            timeout_value = config.get("timeoutSec")
            if timeout_value not in (None, "") and not self._non_negative_number(timeout_value):
                errors.append("Process adapter timeout must be zero or greater.")
        elif adapter_type in cli_local_types:
            cwd_value = optional_text(config.get("cwd"))
            if not cwd_value:
                errors.append(f"{humanize_token(adapter_type)} adapters require an absolute working directory.")
            elif not Path(cwd_value).is_absolute():
                errors.append(f"{humanize_token(adapter_type)} adapters require an absolute working directory.")
            timeout_value = config.get("timeoutSec")
            grace_value = config.get("graceSec")
            if timeout_value not in (None, "") and not self._non_negative_number(timeout_value):
                errors.append(f"{humanize_token(adapter_type)} timeout must be zero or greater.")
            if grace_value not in (None, "") and not self._non_negative_number(grace_value):
                errors.append(f"{humanize_token(adapter_type)} grace period must be zero or greater.")
            if adapter_type == "claude_local":
                turns_value = config.get("maxTurnsPerRun")
                if turns_value not in (None, "") and not self._positive_number(turns_value):
                    errors.append("Claude Local max turns per run must be greater than zero.")
        elif adapter_type == "cursor_cloud":
            if not self._valid_repository_reference(config.get("repository")):
                errors.append("Cursor Cloud adapters require a repository.")
            poll_value = config.get("pollIntervalSec")
            if poll_value not in (None, "") and not self._positive_number(poll_value):
                errors.append("Cursor Cloud poll interval must be greater than zero.")
            timeout_value = config.get("timeoutSec")
            grace_value = config.get("graceSec")
            if timeout_value not in (None, "") and not self._non_negative_number(timeout_value):
                errors.append("Cursor Cloud timeout must be zero or greater.")
            if grace_value not in (None, "") and not self._non_negative_number(grace_value):
                errors.append("Cursor Cloud grace period must be zero or greater.")
            public_url = optional_text(config.get("paperclipPublicUrl"))
            if public_url and not self._valid_web_url(public_url):
                errors.append("Cursor Cloud Paperclip Public URL must be a valid URL.")
            if bool(config.get("enableWebhooks", True)):
                secret = optional_text(
                    config.get("webhook_secret") or dict(config.get("env") or {}).get("CURSOR_WEBHOOK_SECRET")
                )
                if not secret or len(secret) < 32:
                    errors.append(
                        "Cursor Cloud webhook secret must be present and at least 32 characters when webhooks are enabled."
                    )
        if adapter_type == "openclaw_gateway" and not self._valid_web_url(config.get("url")):
            warnings.append("OpenClaw Gateway usually expects a valid gateway URL.")

        return errors, warnings

    def validate_adapter_config(
        self,
        payload: dict[str, Any],
        adapter_id: str | None = None,
    ) -> dict[str, Any]:
        adapter_type = canonical_adapter_type(payload.get("type"))
        config = self._normalize_adapter_config(adapter_type, payload.get("config", {}))
        errors, warnings = self._validate_adapter_contract(adapter_type, config)
        report = {
            "ok": not errors,
            "adapter_type": adapter_type,
            "errors": errors,
            "warnings": warnings,
            "health_status": "config_valid" if not errors else "config_invalid",
            "checked_at": now_iso(),
        }
        if adapter_id:
            state = self.load_state_model()
            adapter = self._find_adapter(state, adapter_id)
            adapter.last_health_status = str(report["health_status"])
            adapter.last_health_at = str(report["checked_at"])
            self._persist(state)
        return report

    def _parse_timestamp(self, value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    def _metric_value_for_event(self, event: CostLedgerEvent, metric: str) -> int:
        if metric == "input_tokens":
            return int(event.input_tokens)
        if metric == "output_tokens":
            return int(event.output_tokens)
        if metric == "total_tokens":
            return int(event.input_tokens) + int(event.output_tokens)
        return int(event.billed_cents)

    def _is_event_in_window(self, event: CostLedgerEvent, window: str) -> bool:
        if window == "lifetime":
            return True
        occurred_at = self._parse_timestamp(event.occurred_at)
        if occurred_at is None:
            return False
        now = datetime.now(timezone.utc)
        return occurred_at.year == now.year and occurred_at.month == now.month

    def _policy_matches_event(self, policy: BudgetPolicy, event: CostLedgerEvent) -> bool:
        if not policy.enabled:
            return False
        if policy.scope_type == "company":
            return True
        if policy.scope_type == "employee":
            return bool(policy.scope_id and event.employee_id == policy.scope_id)
        if policy.scope_type == "project":
            return bool(policy.scope_id and event.project_name == policy.scope_id)
        if policy.scope_type == "work_item":
            return bool(policy.scope_id and event.work_item_id == policy.scope_id)
        return False

    def _policy_matches_work_item(
        self,
        policy: BudgetPolicy,
        employee: EmployeeRecord | None,
        work_item: WorkItemRecord,
    ) -> bool:
        if not policy.enabled:
            return False
        if policy.scope_type == "company":
            return True
        if policy.scope_type == "employee":
            return bool(employee and policy.scope_id == employee.id)
        if policy.scope_type == "project":
            project_name = work_item.project_name or (employee.project_name if employee else None)
            return bool(policy.scope_id and project_name == policy.scope_id)
        if policy.scope_type == "work_item":
            return bool(policy.scope_id and policy.scope_id == work_item.id)
        return False

    def _policy_spend(self, state: PaperclipState, policy: BudgetPolicy) -> int:
        total = 0
        for event in state.cost_ledger:
            if not self._policy_matches_event(policy, event):
                continue
            if not self._is_event_in_window(event, policy.window):
                continue
            total += self._metric_value_for_event(event, policy.metric)
        return total

    def _policy_state(self, policy: BudgetPolicy, spent: int) -> str:
        if not policy.enabled:
            return "disabled"
        if policy.limit in (None, 0):
            return "ok"
        limit_value = int(policy.limit)
        hard_mark = limit_value * float(policy.hard_threshold or 1.0)
        soft_mark = limit_value * float(policy.soft_threshold or 0.8)
        if spent >= hard_mark:
            return "hard_stop"
        if spent >= soft_mark:
            return "soft_warning"
        return "ok"

    def _policy_summary(self, state: PaperclipState, policy: BudgetPolicy) -> dict[str, Any]:
        spent = self._policy_spend(state, policy)
        state_name = self._policy_state(policy, spent)
        remaining = None if policy.limit is None else max(int(policy.limit) - spent, 0)
        return {
            **policy.model_dump(mode="json"),
            "spent": spent,
            "remaining": remaining,
            "state": state_name,
        }

    def _budget_summary(self, state: PaperclipState) -> dict[str, Any]:
        policies = [self._policy_summary(state, policy) for policy in state.budget_policies]
        counts = {
            "ok": len([policy for policy in policies if policy["state"] == "ok"]),
            "soft_warning": len([policy for policy in policies if policy["state"] == "soft_warning"]),
            "hard_stop": len([policy for policy in policies if policy["state"] == "hard_stop"]),
            "disabled": len([policy for policy in policies if policy["state"] == "disabled"]),
        }
        return {
            "total_billed_cents": sum(event.billed_cents for event in state.cost_ledger),
            "policy_count": len(policies),
            "states": counts,
            "policies": policies,
        }

    def _adapter_summary(self, state: PaperclipState) -> dict[str, Any]:
        counts: dict[str, int] = {}
        for adapter_run in state.adapter_runs:
            counts[adapter_run.state] = counts.get(adapter_run.state, 0) + 1
        return {
            "total": len(state.adapters),
            "enabled": len([adapter for adapter in state.adapters if adapter.enabled]),
            "external": len([adapter for adapter in state.adapters if adapter.type != "local_scheduler"]),
            "running": counts.get("running", 0),
            "states": counts,
        }

    def _normalized_run_state(self, adapter_state: str) -> str:
        if adapter_state in {"failed", "cancelled", "timed_out"}:
            return "error"
        if adapter_state == "succeeded":
            return "succeeded"
        return "running"

    def _upsert_external_run_snapshot(self, state: PaperclipState, adapter_run: AdapterRun) -> None:
        marker = f"adapter:{adapter_run.id}"
        snapshot = None
        for run in state.runs:
            if run.scheduler_task_id == marker:
                snapshot = run
                break
        normalized_state = self._normalized_run_state(adapter_run.state)
        if snapshot is None:
            snapshot = RunSnapshot(
                id=new_id("run"),
                employee_id=adapter_run.employee_id or "",
                work_item_id=adapter_run.work_item_id or "",
                scheduler_task_id=marker,
                source_type="external_adapter",
                adapter_id=adapter_run.adapter_id,
                external_run_id=adapter_run.external_run_id,
                context_id=adapter_run.context_id,
                started_at=adapter_run.started_at or adapter_run.last_heartbeat_at or now_iso(),
                finished_at=adapter_run.finished_at,
                state=normalized_state,
                summary=adapter_run.summary,
                error_excerpt=adapter_run.error_excerpt,
            )
            state.runs.append(snapshot)
            return

        snapshot.employee_id = adapter_run.employee_id or snapshot.employee_id
        snapshot.work_item_id = adapter_run.work_item_id or snapshot.work_item_id
        snapshot.source_type = "external_adapter"
        snapshot.adapter_id = adapter_run.adapter_id
        snapshot.external_run_id = adapter_run.external_run_id
        snapshot.context_id = adapter_run.context_id or snapshot.context_id
        snapshot.started_at = snapshot.started_at or adapter_run.started_at or adapter_run.last_heartbeat_at
        snapshot.finished_at = adapter_run.finished_at
        snapshot.state = normalized_state
        snapshot.summary = adapter_run.summary
        snapshot.error_excerpt = adapter_run.error_excerpt

    def _matching_budget_policies(
        self,
        state: PaperclipState,
        employee: EmployeeRecord | None,
        work_item: WorkItemRecord,
    ) -> list[BudgetPolicy]:
        return [
            policy
            for policy in state.budget_policies
            if self._policy_matches_work_item(policy, employee, work_item)
        ]

    def _available_budget_override(
        self,
        state: PaperclipState,
        policy_id: str,
        work_item_id: str,
    ) -> ApprovalRecord | None:
        for approval in state.approvals:
            remaining = integer_value(approval.payload.get("override_dispatches_remaining"), 0)
            if approval.type != "resume_after_budget_stop":
                continue
            if approval.status != "approved":
                continue
            if approval.related_work_item_id != work_item_id:
                continue
            if approval.payload.get("policy_id") != policy_id:
                continue
            if remaining <= 0:
                continue
            return approval
        return None

    def _ensure_budget_stop_approval(
        self,
        state: PaperclipState,
        policy: BudgetPolicy,
        work_item: WorkItemRecord,
        employee: EmployeeRecord | None,
    ) -> ApprovalRecord:
        for approval in state.approvals:
            if approval.type != "resume_after_budget_stop":
                continue
            if approval.status == "rejected":
                continue
            if approval.related_work_item_id != work_item.id:
                continue
            if approval.payload.get("policy_id") != policy.id:
                continue
            if approval.status == "approved" and integer_value(
                approval.payload.get("override_dispatches_remaining"), 0
            ) <= 0:
                continue
            return approval

        return self._create_approval(
            state,
            "resume_after_budget_stop",
            f"Budget override for {work_item.title}",
            "Budget policy requires an explicit board override before this work can continue.",
            {
                "policy_id": policy.id,
                "scope_type": policy.scope_type,
                "scope_id": policy.scope_id,
                "override_dispatches_remaining": 0,
            },
            requested_by="system",
            related_employee_id=employee.id if employee else None,
            related_work_item_id=work_item.id,
        )

    def _enforce_budget_for_work_item(
        self,
        state: PaperclipState,
        employee: EmployeeRecord | None,
        work_item: WorkItemRecord,
    ) -> None:
        override_consumed = False
        for policy in self._matching_budget_policies(state, employee, work_item):
            summary = self._policy_summary(state, policy)
            if summary["state"] != "hard_stop":
                continue
            override = self._available_budget_override(state, policy.id, work_item.id)
            if override:
                override.payload["override_dispatches_remaining"] = max(
                    integer_value(override.payload.get("override_dispatches_remaining"), 0) - 1,
                    0,
                )
                override.updated_at = now_iso()
                override_consumed = True
                continue

            self._ensure_budget_stop_approval(state, policy, work_item, employee)
            work_item.status = "blocked"
            work_item.updated_at = now_iso()
            note = f"Budget hard stop in {policy.scope_type} scope"
            work_item.notes = note if not work_item.notes else f"{work_item.notes}\n{note}"
            self._persist(state)
            raise ValueError(
                f"Dispatch blocked by budget policy: {policy.scope_type} scope is at a hard stop."
            )
        if override_consumed:
            self._persist(state)

    def _normalize_reported_adapter_state(self, raw_state: str | None) -> str:
        value = str(raw_state or "running").strip().lower()
        mapping = {
            "creating": "queued",
            "pending": "queued",
            "queued": "queued",
            "accepted": "running",
            "running": "running",
            "in_progress": "running",
            "finished": "succeeded",
            "completed": "succeeded",
            "complete": "succeeded",
            "succeeded": "succeeded",
            "success": "succeeded",
            "done": "succeeded",
            "failed": "failed",
            "error": "failed",
            "cancelled": "cancelled",
            "canceled": "cancelled",
            "timed_out": "timed_out",
            "timeout": "timed_out",
        }
        return mapping.get(value, value or "running")

    def _report_adapter_run_in_state(
        self,
        state: PaperclipState,
        payload: dict[str, Any],
    ) -> AdapterRun:
        adapter_id = optional_text(payload.get("adapter_id"))
        if not adapter_id:
            raise ValueError("adapter_id is required for adapter run reporting.")
        adapter = self._find_adapter(state, adapter_id)
        if not adapter.enabled:
            raise ValueError("Cannot report runs for a disabled adapter.")
        context_payload = dict(payload.get("context") or {})
        run_id = optional_text(payload.get("run_id") or payload.get("runId") or context_payload.get("runId"))
        work_item_id = optional_text(payload.get("work_item_id") or context_payload.get("taskId"))
        employee_id = optional_text(payload.get("employee_id") or context_payload.get("agentId"))
        raw_status = optional_text(payload.get("raw_status") or payload.get("status"))
        status_source = optional_text(payload.get("status_source"))

        adapter_run = self._find_adapter_run(
            state,
            adapter_run_id=optional_text(payload.get("id")),
            adapter_id=adapter_id,
            external_run_id=optional_text(payload.get("external_run_id")),
            webhook_event_id=optional_text(payload.get("webhook_event_id")),
        )
        if adapter_run is None:
            adapter_run = AdapterRun(
                id=new_id("adapter_run"),
                adapter_id=adapter_id,
            )
            state.adapter_runs.append(adapter_run)

        adapter_run.employee_id = employee_id or adapter_run.employee_id
        adapter_run.work_item_id = work_item_id or adapter_run.work_item_id
        adapter_run.context_id = optional_text(payload.get("context_id")) or adapter_run.context_id
        adapter_run.run_id = run_id or adapter_run.run_id
        adapter_run.wake_reason = (
            optional_text(payload.get("wake_reason") or payload.get("wakeReason") or context_payload.get("wakeReason"))
            or adapter_run.wake_reason
        )
        adapter_run.comment_id = (
            optional_text(payload.get("comment_id") or payload.get("commentId") or context_payload.get("commentId"))
            or adapter_run.comment_id
        )
        adapter_run.approval_id = (
            optional_text(payload.get("approval_id") or payload.get("approvalId") or context_payload.get("approvalId"))
            or adapter_run.approval_id
        )
        adapter_run.webhook_event_id = (
            optional_text(payload.get("webhook_event_id")) or adapter_run.webhook_event_id
        )
        adapter_run.external_run_id = (
            optional_text(payload.get("external_run_id")) or adapter_run.external_run_id
        )
        adapter_run.session_key = optional_text(payload.get("session_key")) or adapter_run.session_key
        adapter_run.raw_status = raw_status or adapter_run.raw_status
        adapter_run.status_source = status_source or adapter_run.status_source
        adapter_run.state = self._normalize_reported_adapter_state(payload.get("state", adapter_run.state))
        adapter_run.summary = optional_text(payload.get("summary")) or adapter_run.summary
        adapter_run.error_excerpt = (
            optional_text(payload.get("error_excerpt"))
            or (adapter_run.summary if adapter_run.state == "failed" else adapter_run.error_excerpt)
        )
        if "result_json" in payload:
            adapter_run.result_json = dict(payload.get("result_json", {}))

        event_time = str(payload.get("occurred_at") or now_iso())
        if adapter_run.started_at is None and adapter_run.state in {"queued", "running", "awaiting_approval"}:
            adapter_run.started_at = str(payload.get("started_at") or event_time)
        if adapter_run.state in {"queued", "running", "awaiting_approval"}:
            adapter_run.last_heartbeat_at = event_time
        if adapter_run.state in {"succeeded", "failed", "cancelled", "timed_out"}:
            adapter_run.finished_at = str(payload.get("finished_at") or event_time)
            adapter_run.last_heartbeat_at = event_time

        self._append_adapter_run_event(
            adapter_run,
            occurred_at=event_time,
            state=adapter_run.state,
            raw_status=adapter_run.raw_status,
            status_source=adapter_run.status_source,
            summary=adapter_run.summary,
            error_excerpt=adapter_run.error_excerpt,
            wake_reason=adapter_run.wake_reason,
            session_key=adapter_run.session_key,
            comment_id=adapter_run.comment_id,
            approval_id=adapter_run.approval_id,
            context_id=adapter_run.context_id,
            webhook_event_id=adapter_run.webhook_event_id,
        )

        employee = None
        if adapter_run.employee_id:
            try:
                employee = self._find_employee(state, adapter_run.employee_id)
            except ValueError:
                employee = None
        work_item = None
        if adapter_run.work_item_id:
            try:
                work_item = self._find_work_item(state, adapter_run.work_item_id)
            except ValueError:
                work_item = None

        if employee is None and work_item and work_item.assignee_employee_id:
            try:
                employee = self._find_employee(state, work_item.assignee_employee_id)
                adapter_run.employee_id = employee.id
            except ValueError:
                employee = None

        if work_item:
            if adapter_run.context_id:
                work_item.linked_context_id = adapter_run.context_id
            work_item.updated_at = now_iso()
            if adapter_run.state in {"queued", "running", "awaiting_approval"}:
                work_item.status = "in_progress"
            elif adapter_run.state == "succeeded":
                work_item.status = "done"
                work_item.last_run_at = adapter_run.finished_at or adapter_run.last_heartbeat_at
                work_item.last_result_summary = shorten(adapter_run.summary)
            elif adapter_run.state in {"failed", "cancelled", "timed_out"}:
                work_item.status = "blocked"
                work_item.last_run_at = adapter_run.finished_at or adapter_run.last_heartbeat_at
                work_item.last_result_summary = shorten(adapter_run.error_excerpt or adapter_run.summary)

        if employee:
            if adapter_run.context_id:
                employee.linked_context_id = adapter_run.context_id
            if adapter_run.state in {"succeeded", "failed", "cancelled", "timed_out"}:
                employee.last_run_at = adapter_run.finished_at or adapter_run.last_heartbeat_at
                employee.last_result_summary = shorten(adapter_run.error_excerpt or adapter_run.summary)

        self._upsert_external_run_snapshot(state, adapter_run)
        return adapter_run

    def _normalize_adapter_webhook_payload(
        self,
        adapter: AdapterDefinition,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        event = dict(payload.get("event", payload))
        adapter_type = canonical_adapter_type(adapter.type)
        if adapter_type in {"codex_local", "openai_codex"}:
            return {
                "adapter_id": adapter.id,
                "employee_id": optional_text(event.get("employee_id")),
                "work_item_id": optional_text(event.get("work_item_id")),
                "context_id": optional_text(event.get("context_id")),
                "run_id": optional_text(event.get("run_id") or event.get("runId")),
                "webhook_event_id": optional_text(
                    payload.get("webhook_event_id") or event.get("event_id") or event.get("id")
                ),
                "external_run_id": optional_text(event.get("run_id") or event.get("id")),
                "state": self._normalize_reported_adapter_state(event.get("status") or event.get("state")),
                "raw_status": optional_text(event.get("status") or event.get("state")),
                "status_source": "webhook",
                "summary": optional_text(event.get("summary") or event.get("message")),
                "error_excerpt": optional_text(event.get("error") or event.get("error_excerpt")),
                "result_json": dict(event.get("result") or event.get("result_json") or {}),
                "occurred_at": event.get("occurred_at") or now_iso(),
            }
        if adapter_type in {"claude_local", "claude_code"}:
            return {
                "adapter_id": adapter.id,
                "employee_id": optional_text(event.get("employee_id")),
                "work_item_id": optional_text(event.get("work_item_id")),
                "context_id": optional_text(event.get("context_id")),
                "run_id": optional_text(event.get("run_id") or event.get("runId")),
                "webhook_event_id": optional_text(
                    payload.get("webhook_event_id") or event.get("event_id") or event.get("id")
                ),
                "external_run_id": optional_text(
                    event.get("session_id") or event.get("run_id") or event.get("id")
                ),
                "session_key": optional_text(event.get("session_id")),
                "state": self._normalize_reported_adapter_state(event.get("state") or event.get("status")),
                "raw_status": optional_text(event.get("status") or event.get("state")),
                "status_source": "webhook",
                "summary": optional_text(event.get("summary") or event.get("message")),
                "error_excerpt": optional_text(event.get("error") or event.get("error_excerpt")),
                "result_json": dict(event.get("artifacts") or event.get("result_json") or {}),
                "occurred_at": event.get("occurred_at") or now_iso(),
            }
        if adapter_type == "cursor_cloud":
            metadata = dict(event.get("metadata") or {})
            return {
                "adapter_id": adapter.id,
                "employee_id": optional_text(metadata.get("agentId") or event.get("employee_id")),
                "work_item_id": optional_text(metadata.get("taskId") or event.get("work_item_id")),
                "context_id": optional_text(metadata.get("contextId") or event.get("context_id")),
                "run_id": optional_text(metadata.get("runId") or event.get("run_id")),
                "wake_reason": optional_text(metadata.get("wakeReason")),
                "comment_id": optional_text(metadata.get("commentId")),
                "approval_id": optional_text(metadata.get("approvalId")),
                "webhook_event_id": optional_text(
                    payload.get("webhook_event_id") or event.get("event_id") or event.get("id")
                ),
                "external_run_id": optional_text(event.get("agentId") or event.get("id")),
                "session_key": optional_text(event.get("agentId")),
                "state": self._normalize_reported_adapter_state(event.get("status") or event.get("state")),
                "raw_status": optional_text(event.get("status") or event.get("state")),
                "status_source": "webhook",
                "summary": optional_text(event.get("summary") or event.get("message")),
                "error_excerpt": optional_text(event.get("error") or event.get("error_excerpt")),
                "result_json": {"cursor_event": event},
                "occurred_at": event.get("occurred_at") or event.get("occurredAt") or now_iso(),
            }
        return {
            "adapter_id": adapter.id,
            "employee_id": optional_text(event.get("employee_id")),
            "work_item_id": optional_text(event.get("work_item_id")),
            "context_id": optional_text(event.get("context_id")),
            "run_id": optional_text(event.get("run_id") or event.get("runId")),
            "wake_reason": optional_text(
                event.get("wake_reason")
                or event.get("wakeReason")
                or dict(event.get("context") or {}).get("wakeReason")
            ),
            "comment_id": optional_text(
                event.get("comment_id")
                or event.get("commentId")
                or dict(event.get("context") or {}).get("commentId")
            ),
            "approval_id": optional_text(
                event.get("approval_id")
                or event.get("approvalId")
                or dict(event.get("context") or {}).get("approvalId")
            ),
            "webhook_event_id": optional_text(
                payload.get("webhook_event_id") or event.get("event_id") or event.get("id")
            ),
            "external_run_id": optional_text(
                event.get("external_run_id") or event.get("run_id") or event.get("id")
            ),
            "state": self._normalize_reported_adapter_state(event.get("state") or event.get("status")),
            "raw_status": optional_text(event.get("status") or event.get("state")),
            "status_source": "webhook",
            "summary": optional_text(event.get("summary") or event.get("message")),
            "error_excerpt": optional_text(event.get("error") or event.get("error_excerpt")),
            "result_json": dict(event.get("result") or event.get("result_json") or {}),
            "context": dict(event.get("context") or {}),
            "occurred_at": event.get("occurred_at") or now_iso(),
        }

    def _latest_run_for_work_item(
        self, state: PaperclipState, work_item_id: str, scheduler_task_id: str | None = None
    ) -> RunSnapshot | None:
        candidates = [
            run
            for run in state.runs
            if run.work_item_id == work_item_id
            and (scheduler_task_id is None or run.scheduler_task_id == scheduler_task_id)
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda item: item.started_at or "")

    def _refresh_employee_links(self, state: PaperclipState) -> None:
        open_work = {work.id: work for work in state.work_items if work.status in OPEN_WORK_STATUSES}
        for employee in state.employees:
            linked_ids: list[str] = []
            linked_context: str | None = None
            for work_item in open_work.values():
                if work_item.assignee_employee_id != employee.id:
                    continue
                if work_item.linked_scheduler_task_id:
                    linked_ids.append(work_item.linked_scheduler_task_id)
                if work_item.linked_context_id and linked_context is None:
                    linked_context = work_item.linked_context_id
            employee.linked_scheduler_task_ids = linked_ids
            employee.linked_context_id = linked_context

    def _desired_task_state(self, employee: EmployeeRecord, work_item: WorkItemRecord) -> str:
        if not employee.enabled or employee.paused:
            return "disabled"
        if work_item.status in TERMINAL_WORK_STATUSES:
            return "disabled"
        return "idle"

    def _disable_linked_task(self, work_item: WorkItemRecord) -> None:
        if not work_item.linked_scheduler_task_id:
            return
        try:
            self.scheduler_backend.update_task(work_item.linked_scheduler_task_id, {"state": "disabled"})
        except Exception:
            pass

    def _remove_linked_task(self, work_item: WorkItemRecord) -> None:
        task_id = work_item.linked_scheduler_task_id
        if not task_id:
            return
        try:
            self.scheduler_backend.delete_task(task_id)
        except Exception:
            pass
        work_item.linked_scheduler_task_id = None

    def _compose_prompt(
        self,
        state: PaperclipState,
        employee: EmployeeRecord,
        work_item: WorkItemRecord,
    ) -> str:
        project_name = work_item.project_name or employee.project_name or state.settings.default_project_name
        sections = [
            "## Role",
            employee.default_prompt.strip() or "Operate as a focused Agent Zero employee.",
            "",
            "## Paperclip Zero Context",
            f"- Employee: {employee.name} ({employee.role})",
            f"- Preferred Agent Zero profile: {employee.agent_profile}",
            f"- Project: {project_name or 'None'}",
            f"- Work item: {work_item.title}",
            f"- Priority: {work_item.priority}",
            f"- Status: {work_item.status}",
            "",
            "## Work Item Description",
            work_item.description.strip() or "No description provided.",
        ]
        if work_item.notes.strip():
            sections.extend(["", "## Operator Notes", work_item.notes.strip()])
        sections.extend(
            [
                "",
                "## Execution Expectations",
                "- Continue from prior context if one exists.",
                "- Summarize concrete work completed or blockers encountered.",
                "- If blocked, explain the blocker clearly in the final response.",
            ]
        )
        return "\n".join(sections).strip()

    def _scheduler_payload(
        self,
        state: PaperclipState,
        employee: EmployeeRecord,
        work_item: WorkItemRecord,
    ) -> dict[str, Any]:
        task_type = "scheduled" if employee.schedule.enabled else "adhoc"
        payload: dict[str, Any] = {
            "name": f"Paperclip Zero - {employee.name} - {work_item.title}",
            "type": task_type,
            "state": self._desired_task_state(employee, work_item),
            "system_prompt": state.settings.default_system_prompt,
            "prompt": self._compose_prompt(state, employee, work_item),
            "project_name": work_item.project_name or employee.project_name or state.settings.default_project_name or None,
            "context_id": work_item.linked_context_id or new_id("ctx"),
            "updated_at": now_iso(),
            "attachments": [],
        }
        if task_type == "scheduled":
            payload["schedule"] = employee.schedule.model_dump()
        return payload

    def _persist(self, state: PaperclipState) -> None:
        self._normalize_org_relationships(state)
        self._normalize_governance_rule_scopes(state)
        self._normalize_adapter_registry(state)
        self._refresh_employee_links(state)
        self.save_state_model(state)

    def _create_employee_in_state(
        self,
        state: PaperclipState,
        payload: dict[str, Any],
    ) -> EmployeeRecord:
        employee = EmployeeRecord(
            id=new_id("emp"),
            name=str(payload.get("name", "")).strip() or "New Employee",
            role=str(payload.get("role", "general")).strip() or "general",
            reports_to=optional_text(payload.get("reports_to")),
            project_name=optional_text(payload.get("project_name")),
            agent_profile=str(payload.get("agent_profile", "agent0")).strip() or "agent0",
            default_prompt=str(payload.get("default_prompt", "")).strip(),
            schedule=EmployeeSchedule.model_validate(payload.get("schedule", {})),
            enabled=bool(payload.get("enabled", True)),
            paused=bool(payload.get("paused", False)),
        )
        state.employees.append(employee)
        return employee

    def _save_adapter_in_state(
        self,
        state: PaperclipState,
        payload: dict[str, Any],
        adapter_id: str | None = None,
    ) -> AdapterDefinition:
        if adapter_id:
            adapter = self._find_adapter(state, adapter_id)
        else:
            timestamp = now_iso()
            adapter = AdapterDefinition(
                id=new_id("adapter"),
                name="New Adapter",
                created_at=timestamp,
                updated_at=timestamp,
            )
            state.adapters.append(adapter)

        adapter.name = str(payload.get("name", adapter.name)).strip() or adapter.name
        adapter.type = canonical_adapter_type(payload.get("type", adapter.type))
        adapter.enabled = bool(payload.get("enabled", adapter.enabled))
        adapter.config = self._normalize_adapter_config(
            adapter.type,
            payload.get("config", adapter.config or {}),
        )
        adapter.capabilities = {
            **self._adapter_capabilities(adapter.type),
            **dict(payload.get("capabilities", adapter.capabilities or {})),
        }
        adapter.updated_at = now_iso()
        return adapter

    def create_employee(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        employee = self._create_employee_in_state(state, payload)
        self._persist(state)
        return employee.model_dump(mode="json")

    def request_employee_creation(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        effect, rule = self._evaluate_governance_action(state, "create_employee")
        if effect == "deny":
            raise ValueError("Employee creation is blocked by governance rules.")
        if effect == "allow":
            employee = self.create_employee(payload)
            return {"status": "approved", "employee": employee, "approval": None}

        approval = self._create_approval(
            state,
            "hire_employee",
            f"Approve new employee: {str(payload.get('name', '')).strip() or 'New Employee'}",
            "Employee creation requires board approval before it is added to the org.",
            dict(payload),
            rule_id=rule.id if rule else None,
        )
        self._persist(state)
        return {
            "status": "pending_approval",
            "approval": approval.model_dump(mode="json"),
            "employee": None,
        }

    def update_employee(self, employee_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        employee = self._find_employee(state, employee_id)
        if "name" in payload:
            employee.name = str(payload.get("name", "")).strip() or employee.name or "New Employee"
        if "role" in payload:
            employee.role = str(payload.get("role", "")).strip() or "general"
        if "reports_to" in payload:
            employee.reports_to = optional_text(payload.get("reports_to"))
        if "project_name" in payload:
            employee.project_name = optional_text(payload.get("project_name"))
        if "agent_profile" in payload:
            employee.agent_profile = str(payload.get("agent_profile", "")).strip() or "agent0"
        if "default_prompt" in payload:
            employee.default_prompt = str(payload.get("default_prompt", "")).strip()
        if "enabled" in payload:
            employee.enabled = bool(payload["enabled"])
        if "paused" in payload:
            employee.paused = bool(payload["paused"])
        if "schedule" in payload:
            employee.schedule = EmployeeSchedule.model_validate(payload["schedule"])
        for work_item in state.work_items:
            if work_item.assignee_employee_id == employee.id and work_item.linked_scheduler_task_id:
                self._upsert_scheduler_task(state, employee, work_item)
        self._persist(state)
        return employee.model_dump(mode="json")

    def delete_employee(self, employee_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        _employee = self._find_employee(state, employee_id)
        for work_item in state.work_items:
            if work_item.assignee_employee_id == employee_id:
                self._remove_linked_task(work_item)
                work_item.assignee_employee_id = None
                if work_item.status in OPEN_WORK_STATUSES - {"todo"}:
                    work_item.status = "todo"
                work_item.updated_at = now_iso()
        state.employees = [item for item in state.employees if item.id != employee_id]
        self._persist(state)
        return {"deleted": True, "employee_id": employee_id}

    def list_approvals(self) -> list[dict[str, Any]]:
        state = self.load_state_model()
        approvals = sorted(
            (item.model_dump(mode="json") for item in state.approvals),
            key=lambda item: (item.get("status") != "pending", item.get("created_at", "")),
        )
        return approvals

    def approve_approval(self, approval_id: str, note: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        approval = self._find_approval(state, approval_id)
        if approval.status != "pending":
            raise ValueError("Only pending approvals can be approved.")

        employee: dict[str, Any] | None = None
        adapter: dict[str, Any] | None = None
        if approval.type == "hire_employee":
            created_employee = self._create_employee_in_state(state, approval.payload)
            approval.related_employee_id = created_employee.id
            employee = created_employee.model_dump(mode="json")
        if approval.type == "resume_after_budget_stop":
            approval.payload["override_dispatches_remaining"] = max(
                integer_value(approval.payload.get("override_dispatches_remaining"), 0),
                1,
            )
        if approval.type == "external_adapter_enable":
            created_adapter = self._save_adapter_in_state(
                state,
                dict(approval.payload.get("adapter", {})),
                adapter_id=optional_text(approval.payload.get("adapter_id")),
            )
            approval.payload["resolved_adapter_id"] = created_adapter.id
            adapter = created_adapter.model_dump(mode="json")

        self._resolve_approval(approval, "approved", note)
        self._persist(state)
        return {
            "approval": approval.model_dump(mode="json"),
            "employee": employee,
            "adapter": adapter,
        }

    def reject_approval(self, approval_id: str, note: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        approval = self._find_approval(state, approval_id)
        if approval.status != "pending":
            raise ValueError("Only pending approvals can be rejected.")
        self._resolve_approval(approval, "rejected", note)
        self._persist(state)
        return {"approval": approval.model_dump(mode="json")}

    def save_governance_rule(self, payload: dict[str, Any], rule_id: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        if rule_id:
            rule = self._find_governance_rule(state, rule_id)
        else:
            rule = GovernanceRule(
                id=new_id("rule"),
                action="dispatch_work",
                created_at=now_iso(),
                updated_at=now_iso(),
            )
            state.governance_rules.append(rule)
        rule.action = str(payload.get("action", rule.action)).strip() or rule.action
        rule.scope_type = str(payload.get("scope_type", rule.scope_type)).strip() or "global"
        rule.scope_id = self._normalize_governance_scope_id(
            rule.scope_type,
            payload.get("scope_id"),
        )
        rule.effect = str(payload.get("effect", rule.effect)).strip() or "require_approval"
        rule.conditions = dict(payload.get("conditions", rule.conditions or {}))
        rule.updated_at = now_iso()
        self._persist(state)
        return rule.model_dump(mode="json")

    def delete_governance_rule(self, rule_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        _rule = self._find_governance_rule(state, rule_id)
        state.governance_rules = [item for item in state.governance_rules if item.id != rule_id]
        if not state.governance_rules:
            self._ensure_governance_rules(state)
        self._persist(state)
        return {"deleted": True, "rule_id": rule_id}

    def save_budget_policy(self, payload: dict[str, Any], policy_id: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        if policy_id:
            policy = self._find_budget_policy(state, policy_id)
        else:
            timestamp = now_iso()
            policy = BudgetPolicy(id=new_id("budget"), created_at=timestamp, updated_at=timestamp)
            state.budget_policies.append(policy)

        policy.scope_type = str(payload.get("scope_type", policy.scope_type)).strip() or "company"
        policy.scope_id = optional_text(payload.get("scope_id"))
        policy.metric = str(payload.get("metric", policy.metric)).strip() or "billed_cents"
        policy.window = str(payload.get("window", policy.window)).strip() or "lifetime"
        raw_limit = payload.get("limit", policy.limit)
        policy.limit = None if raw_limit in (None, "") else integer_value(raw_limit)
        policy.soft_threshold = float_value(payload.get("soft_threshold", policy.soft_threshold), 0.8)
        policy.hard_threshold = float_value(payload.get("hard_threshold", policy.hard_threshold), 1.0)
        policy.enabled = bool(payload.get("enabled", policy.enabled))
        policy.pause_on_hard_stop = bool(
            payload.get("pause_on_hard_stop", policy.pause_on_hard_stop)
        )
        policy.notify_on_soft_stop = bool(
            payload.get("notify_on_soft_stop", policy.notify_on_soft_stop)
        )
        policy.updated_at = now_iso()
        self._persist(state)
        return policy.model_dump(mode="json")

    def delete_budget_policy(self, policy_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        _policy = self._find_budget_policy(state, policy_id)
        state.budget_policies = [item for item in state.budget_policies if item.id != policy_id]
        self._persist(state)
        return {"deleted": True, "policy_id": policy_id}

    def record_cost_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        event = CostLedgerEvent(
            id=new_id("cost"),
            source_type=str(payload.get("source_type", "external_adapter")).strip() or "external_adapter",
            adapter_id=optional_text(payload.get("adapter_id")),
            adapter_kind=optional_text(payload.get("adapter_kind")),
            employee_id=optional_text(payload.get("employee_id")),
            work_item_id=optional_text(payload.get("work_item_id")),
            project_name=optional_text(payload.get("project_name")),
            provider=optional_text(payload.get("provider")),
            model=optional_text(payload.get("model")),
            input_tokens=integer_value(payload.get("input_tokens")),
            output_tokens=integer_value(payload.get("output_tokens")),
            billed_cents=integer_value(payload.get("billed_cents")),
            occurred_at=str(payload.get("occurred_at") or now_iso()),
            metadata=dict(payload.get("metadata", {})),
        )
        state.cost_ledger.append(event)
        self._persist(state)
        return event.model_dump(mode="json")

    def save_adapter(self, payload: dict[str, Any], adapter_id: str | None = None) -> dict[str, Any]:
        validation = self.validate_adapter_config(payload, adapter_id=adapter_id if adapter_id else None)
        if not validation["ok"]:
            raise ValueError(validation["errors"][0])
        state = self.load_state_model()
        adapter = self._save_adapter_in_state(state, payload, adapter_id=adapter_id)
        adapter.last_health_status = str(validation["health_status"])
        adapter.last_health_at = str(validation["checked_at"])
        self._persist(state)
        return adapter.model_dump(mode="json")

    def request_adapter_save(
        self,
        payload: dict[str, Any],
        adapter_id: str | None = None,
    ) -> dict[str, Any]:
        desired_type = canonical_adapter_type(payload.get("type", "http"))
        validation = self.validate_adapter_config(payload)
        if not validation["ok"]:
            raise ValueError(validation["errors"][0])
        state = self.load_state_model()
        existing_adapter = self._find_adapter(state, adapter_id) if adapter_id else None
        desired_enabled = bool(
            payload.get(
                "enabled",
                existing_adapter.enabled if existing_adapter is not None else True,
            )
        )
        requires_enable_approval = (
            desired_type != "local_scheduler"
            and desired_enabled
            and (existing_adapter is None or existing_adapter.enabled is False)
        )
        if not requires_enable_approval:
            adapter = self.save_adapter(payload, adapter_id=adapter_id)
            return {"status": "approved", "adapter": adapter, "approval": None}

        effect, rule = self._evaluate_governance_action(
            state,
            "enable_adapter",
            scope_type="adapter",
            scope_id=desired_type,
        )
        if effect == "deny":
            raise ValueError("Adapter enablement is blocked by governance rules.")
        if effect == "allow":
            adapter = self.save_adapter(payload, adapter_id=adapter_id)
            return {"status": "approved", "adapter": adapter, "approval": None}

        approval = self._create_approval(
            state,
            "external_adapter_enable",
            f"Approve adapter enablement: {str(payload.get('name', '')).strip() or desired_type}",
            "Enabling this external adapter requires board approval before it can report into the control plane.",
            {"adapter": dict(payload), "adapter_id": adapter_id},
            rule_id=rule.id if rule else None,
        )
        self._persist(state)
        return {"status": "pending_approval", "adapter": None, "approval": approval.model_dump(mode="json")}

    def delete_adapter(self, adapter_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        adapter = self._find_adapter(state, adapter_id)
        if adapter.id == DEFAULT_ADAPTER_ID:
            raise ValueError("The default local scheduler adapter cannot be deleted.")
        state.adapters = [item for item in state.adapters if item.id != adapter_id]
        state.adapter_runs = [item for item in state.adapter_runs if item.adapter_id != adapter_id]
        self._persist(state)
        return {"deleted": True, "adapter_id": adapter_id}

    def report_adapter_run(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        adapter_run = self._report_adapter_run_in_state(state, payload)
        self._persist(state)
        return adapter_run.model_dump(mode="json")

    def report_adapter_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        adapter_id = optional_text(payload.get("adapter_id"))
        if not adapter_id:
            raise ValueError("adapter_id is required for adapter webhook reporting.")
        adapter = self._find_adapter(state, adapter_id)
        expected_signature_secret = optional_text(
            adapter.config.get("webhook_secret")
            or dict(adapter.config.get("env") or {}).get("CURSOR_WEBHOOK_SECRET")
        )
        provided_signature = optional_text(payload.get("webhook_signature"))
        if expected_signature_secret:
            event_payload = payload.get("event", payload)
            expected_signature = "sha256=" + hmac.new(
                expected_signature_secret.encode(),
                canonical_json(event_payload).encode(),
                hashlib.sha256,
            ).hexdigest()
            if provided_signature != expected_signature:
                raise ValueError("Invalid webhook signature for adapter reporting.")
        else:
            expected_token = optional_text(adapter.config.get("webhook_token"))
            provided_token = optional_text(payload.get("webhook_token"))
            if expected_token and provided_token != expected_token:
                raise ValueError("Invalid webhook token for adapter reporting.")
        normalized = self._normalize_adapter_webhook_payload(adapter, payload)
        if not normalized.get("external_run_id"):
            raise ValueError("Webhook payload is missing an external run identifier.")
        webhook_event_id = optional_text(normalized.get("webhook_event_id"))
        if webhook_event_id and webhook_event_id in state.processed_webhook_ids:
            existing = self._find_adapter_run(
                state,
                adapter_id=adapter.id,
                external_run_id=optional_text(normalized.get("external_run_id")),
                webhook_event_id=webhook_event_id,
            )
            if existing is not None:
                return existing.model_dump(mode="json")
        adapter_run = self._report_adapter_run_in_state(state, normalized)
        if webhook_event_id:
            self._remember_processed_webhook(state, webhook_event_id)
        self._persist(state)
        return adapter_run.model_dump(mode="json")

    def reorder_employees(self, employee_ids: list[str]) -> list[dict[str, Any]]:
        state = self.load_state_model()
        order = {employee_id: index for index, employee_id in enumerate(employee_ids)}
        state.employees.sort(key=lambda employee: order.get(employee.id, len(order)))
        self._persist(state)
        return [item.model_dump(mode="json") for item in state.employees]

    def create_work_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        assignee_id = optional_text(payload.get("assignee_employee_id"))
        assignee = self._find_employee(state, assignee_id) if assignee_id else None
        explicit_project_name = optional_text(payload.get("project_name"))
        work_item = WorkItemRecord(
            id=new_id("work"),
            title=str(payload.get("title", "")).strip() or "Untitled work item",
            description=str(payload.get("description", "")).strip(),
            status=str(payload.get("status", "todo")).strip() or "todo",
            priority=str(payload.get("priority", "medium")).strip() or "medium",
            assignee_employee_id=assignee_id,
            project_name=explicit_project_name or (assignee.project_name if assignee else None),
            notes=str(payload.get("notes", "")).strip(),
            created_at=now_iso(),
            updated_at=now_iso(),
        )
        state.work_items.append(work_item)
        self._persist(state)
        return work_item.model_dump(mode="json")

    def update_work_item(self, work_item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        for key in ("title", "description", "status", "priority", "notes"):
            if key in payload:
                setattr(work_item, key, str(payload.get(key, "")).strip())
        if "assignee_employee_id" in payload:
            work_item.assignee_employee_id = optional_text(payload.get("assignee_employee_id"))
        if "project_name" in payload:
            work_item.project_name = optional_text(payload.get("project_name"))
        work_item.updated_at = now_iso()
        if not work_item.assignee_employee_id:
            if work_item.linked_scheduler_task_id:
                self._remove_linked_task(work_item)
            if work_item.status in OPEN_WORK_STATUSES - {"todo"}:
                work_item.status = "todo"
        elif work_item.linked_scheduler_task_id:
            employee = self._find_employee(state, work_item.assignee_employee_id)
            self._upsert_scheduler_task(state, employee, work_item)
        self._persist(state)
        return work_item.model_dump(mode="json")

    def delete_work_item(self, work_item_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        if work_item.linked_scheduler_task_id:
            try:
                self.scheduler_backend.delete_task(work_item.linked_scheduler_task_id)
            except Exception:
                pass
        state.work_items = [item for item in state.work_items if item.id != work_item_id]
        state.runs = [item for item in state.runs if item.work_item_id != work_item_id]
        self._persist(state)
        return {"deleted": True, "work_item_id": work_item_id}

    def assign_work_item(self, work_item_id: str, employee_id: str | None) -> dict[str, Any]:
        return self.update_work_item(work_item_id, {"assignee_employee_id": employee_id})

    def requeue_work_item(self, work_item_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        work_item.status = "todo"
        work_item.updated_at = now_iso()
        if work_item.linked_scheduler_task_id:
            if work_item.assignee_employee_id:
                employee = self._find_employee(state, work_item.assignee_employee_id)
                next_state = self._desired_task_state(employee, work_item)
            else:
                next_state = "disabled"
            self.scheduler_backend.update_task(work_item.linked_scheduler_task_id, {"state": next_state})
        self._persist(state)
        return work_item.model_dump(mode="json")

    def block_work_item(self, work_item_id: str, note: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        work_item.status = "blocked"
        if note:
            work_item.notes = note.strip()
        work_item.updated_at = now_iso()
        self._disable_linked_task(work_item)
        self._persist(state)
        return work_item.model_dump(mode="json")

    def complete_work_item(self, work_item_id: str, summary: str | None = None) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        work_item.status = "done"
        work_item.updated_at = now_iso()
        if summary:
            work_item.last_result_summary = shorten(summary)
        self._disable_linked_task(work_item)
        self._persist(state)
        return work_item.model_dump(mode="json")

    def _upsert_scheduler_task(
        self,
        state: PaperclipState,
        employee: EmployeeRecord,
        work_item: WorkItemRecord,
    ) -> dict[str, Any]:
        payload = self._scheduler_payload(state, employee, work_item)
        existing = (
            self.scheduler_backend.get_task(work_item.linked_scheduler_task_id)
            if work_item.linked_scheduler_task_id
            else None
        )
        desired_type = payload["type"]
        if existing and existing.get("type") != desired_type:
            try:
                self.scheduler_backend.delete_task(existing["uuid"])
            except Exception:
                pass
            work_item.linked_scheduler_task_id = None
            existing = None
        if existing:
            task = self.scheduler_backend.update_task(existing["uuid"], payload)
        else:
            task = self.scheduler_backend.create_task(payload)
        work_item.linked_context_id = str(task.get("context_id") or payload["context_id"])
        work_item.linked_scheduler_task_id = str(task.get("uuid"))
        work_item.project_name = work_item.project_name or employee.project_name or state.settings.default_project_name or None
        work_item.updated_at = now_iso()
        if work_item.status == "todo":
            work_item.status = "queued"
        employee.linked_context_id = work_item.linked_context_id
        return task

    def dispatch_work_item(self, work_item_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        work_item = self._find_work_item(state, work_item_id)
        if not work_item.assignee_employee_id:
            raise ValueError("Assign the work item before dispatching it.")
        if work_item.status in TERMINAL_WORK_STATUSES:
            work_item.status = "queued"
        employee = self._find_employee(state, work_item.assignee_employee_id)
        self._enforce_budget_for_work_item(state, employee, work_item)
        self._upsert_scheduler_task(state, employee, work_item)
        self._persist(state)
        return work_item.model_dump(mode="json")

    def pause_employee(self, employee_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        employee = self._find_employee(state, employee_id)
        employee.paused = True
        for task_id in employee.linked_scheduler_task_ids:
            self.scheduler_backend.update_task(task_id, {"state": "disabled"})
        self._persist(state)
        return employee.model_dump(mode="json")

    def resume_employee(self, employee_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        employee = self._find_employee(state, employee_id)
        employee.paused = False
        for work_item in state.work_items:
            if work_item.assignee_employee_id != employee.id or not work_item.linked_scheduler_task_id:
                continue
            next_state = self._desired_task_state(employee, work_item)
            self.scheduler_backend.update_task(work_item.linked_scheduler_task_id, {"state": next_state})
        self._persist(state)
        return employee.model_dump(mode="json")

    def invoke_employee(self, employee_id: str) -> dict[str, Any]:
        state = self.load_state_model()
        employee = self._find_employee(state, employee_id)
        if employee.paused:
            raise ValueError("Resume the employee before invoking it.")
        candidates = [
            work_item
            for work_item in state.work_items
            if work_item.assignee_employee_id == employee_id and work_item.status in {"todo", "queued", "in_progress"}
        ]
        if not candidates:
            raise ValueError("No open work items are assigned to this employee.")
        candidates.sort(
            key=lambda item: (
                PRIORITY_ORDER.get(item.priority, PRIORITY_ORDER["medium"]),
                item.updated_at,
            )
        )
        work_item = candidates[0]
        self._enforce_budget_for_work_item(state, employee, work_item)
        if not work_item.linked_scheduler_task_id:
            self._upsert_scheduler_task(state, employee, work_item)
        task = self.scheduler_backend.run_task(work_item.linked_scheduler_task_id)
        work_item.status = "in_progress"
        work_item.updated_at = now_iso()
        employee.linked_context_id = work_item.linked_context_id
        snapshot = self._latest_run_for_work_item(state, work_item.id, work_item.linked_scheduler_task_id)
        if snapshot is None or snapshot.finished_at:
            snapshot = RunSnapshot(
                id=new_id("run"),
                employee_id=employee.id,
                work_item_id=work_item.id,
                scheduler_task_id=work_item.linked_scheduler_task_id,
                source_type="local_scheduler",
                adapter_id=DEFAULT_ADAPTER_ID,
                context_id=work_item.linked_context_id,
                started_at=now_iso(),
                state="running",
            )
            state.runs.append(snapshot)
        else:
            snapshot.state = "running"
            snapshot.started_at = snapshot.started_at or now_iso()
            snapshot.finished_at = None
        self._persist(state)
        return {
            "employee": employee.model_dump(mode="json"),
            "work_item": work_item.model_dump(mode="json"),
            "task": task,
            "run_snapshot": snapshot.model_dump(mode="json"),
        }

    def reconcile_runs(self) -> dict[str, Any]:
        state = self.load_state_model()
        changed = False
        for work_item in state.work_items:
            task_id = work_item.linked_scheduler_task_id
            if not task_id:
                continue
            task = self.scheduler_backend.get_task(task_id)
            if not task:
                continue
            employee = (
                self._find_employee(state, work_item.assignee_employee_id)
                if work_item.assignee_employee_id
                else None
            )
            latest_snapshot = self._latest_run_for_work_item(state, work_item.id, task_id)
            if task.get("state") == "running":
                if latest_snapshot is None or latest_snapshot.finished_at:
                    state.runs.append(
                        RunSnapshot(
                            id=new_id("run"),
                            employee_id=employee.id if employee else "",
                            work_item_id=work_item.id,
                            scheduler_task_id=task_id,
                            source_type="local_scheduler",
                            adapter_id=DEFAULT_ADAPTER_ID,
                            context_id=work_item.linked_context_id,
                            started_at=str(task.get("updated_at") or now_iso()),
                            state="running",
                        )
                    )
                    changed = True
                continue

            last_run = task.get("last_run")
            if not last_run or last_run == work_item.last_run_at:
                continue

            summary = shorten(str(task.get("last_result") or "").strip())
            is_error = task.get("state") == "error" or bool(summary and summary.startswith("ERROR:"))
            next_state = "error" if is_error else "succeeded"

            if latest_snapshot and latest_snapshot.state == "running" and latest_snapshot.finished_at is None:
                latest_snapshot.state = next_state
                latest_snapshot.summary = summary
                latest_snapshot.error_excerpt = summary if is_error else None
                latest_snapshot.finished_at = str(task.get("updated_at") or last_run)
            else:
                state.runs.append(
                    RunSnapshot(
                        id=new_id("run"),
                        employee_id=employee.id if employee else "",
                        work_item_id=work_item.id,
                        scheduler_task_id=task_id,
                        source_type="local_scheduler",
                        adapter_id=DEFAULT_ADAPTER_ID,
                        context_id=work_item.linked_context_id,
                        started_at=str(last_run),
                        finished_at=str(task.get("updated_at") or last_run),
                        state=next_state,
                        summary=summary,
                        error_excerpt=summary if is_error else None,
                    )
                )
            work_item.last_run_at = str(last_run)
            work_item.last_result_summary = summary
            work_item.updated_at = now_iso()
            work_item.status = "blocked" if is_error else "done"
            self._disable_linked_task(work_item)
            if employee:
                employee.last_run_at = str(last_run)
                employee.last_result_summary = summary
            changed = True

        if changed:
            self._persist(state)
        return self._state_payload(state)

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        state = self.load_state_model()
        for run in state.runs:
            if run.id == run_id:
                return run.model_dump(mode="json")
        return None

    def get_settings(self) -> dict[str, Any]:
        state = self.load_state_model()
        return state.settings.model_dump(mode="json")

    def save_settings(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self.load_state_model()
        updates = state.settings.model_dump()
        updates.update(payload)
        state.settings = PaperclipSettings.model_validate(updates)
        self._persist(state)
        return state.settings.model_dump(mode="json")

    def _state_payload(self, state: PaperclipState) -> dict[str, Any]:
        self._refresh_employee_links(state)
        employees = [item.model_dump(mode="json") for item in state.employees]
        work_items = sorted(
            (item.model_dump(mode="json") for item in state.work_items),
            key=lambda item: item.get("updated_at", ""),
            reverse=True,
        )
        runs = sorted(
            (item.model_dump(mode="json") for item in state.runs),
            key=lambda item: item.get("started_at") or "",
            reverse=True,
        )
        approvals = sorted(
            (item.model_dump(mode="json") for item in state.approvals),
            key=lambda item: (item.get("status") != "pending", item.get("created_at", "")),
        )
        governance_rules = sorted(
            (item.model_dump(mode="json") for item in state.governance_rules),
            key=lambda item: (item.get("action", ""), item.get("created_at", "")),
        )
        budget_policies = [
            item.model_dump(mode="json")
            for item in sorted(state.budget_policies, key=lambda policy: policy.created_at or "")
        ]
        cost_ledger = sorted(
            (item.model_dump(mode="json") for item in state.cost_ledger),
            key=lambda item: item.get("occurred_at", ""),
            reverse=True,
        )
        adapters = [
            self._adapter_view(state, item)
            for item in sorted(state.adapters, key=lambda adapter: adapter.created_at or "")
        ]
        adapter_runs = sorted(
            (self._adapter_run_view(item) for item in state.adapter_runs),
            key=lambda item: item.get("last_heartbeat_at") or item.get("started_at") or "",
            reverse=True,
        )
        summary = {
            "employee_count": len(employees),
            "active_employee_count": len(
                [item for item in state.employees if item.enabled and not item.paused]
            ),
            "open_work_count": len(
                [item for item in state.work_items if item.status in OPEN_WORK_STATUSES]
            ),
            "blocked_work_count": len(
                [item for item in state.work_items if item.status == "blocked"]
            ),
            "running_count": len([item for item in state.runs if item.state == "running"]),
        }
        return {
            "employees": employees,
            "work_items": work_items,
            "runs": runs,
            "approvals": approvals,
            "governance_rules": governance_rules,
            "budget_policies": budget_policies,
            "cost_ledger": cost_ledger,
            "budget_summary": self._budget_summary(state),
            "adapters": adapters,
            "adapter_runs": adapter_runs,
            "adapter_summary": self._adapter_summary(state),
            "summary": summary,
            "settings": state.settings.model_dump(mode="json"),
            "role_options": self._build_role_options(state),
            "project_options": self._build_project_options(),
            "agent_profile_options": self._build_agent_profile_options(),
            "adapter_type_options": self._build_adapter_type_options(),
        }

    def get_dashboard_state(self) -> dict[str, Any]:
        reconciled = self.reconcile_runs()
        return reconciled


def create_service(
    base_dir: Path | str | None = None,
    scheduler_backend: SchedulerBackend | None = None,
) -> RuntimeService:
    return RuntimeService(base_dir=base_dir, scheduler_backend=scheduler_backend)
