from __future__ import annotations

import copy
import json
from dataclasses import asdict, dataclass, field


class ModelBase:
    def model_dump(self, mode: str = "python") -> dict:
        return asdict(self)

    def model_dump_json(self, indent: int | None = None) -> str:
        return json.dumps(self.model_dump(), indent=indent)

    def model_copy(self, deep: bool = False):
        return copy.deepcopy(self) if deep else copy.copy(self)


@dataclass
class EmployeeSchedule(ModelBase):
    enabled: bool = False
    minute: str = "0"
    hour: str = "*"
    day: str = "*"
    month: str = "*"
    weekday: str = "*"
    timezone: str = "UTC"

    @classmethod
    def model_validate(cls, data: dict | None):
        data = data or {}
        return cls(
            enabled=bool(data.get("enabled", False)),
            minute=str(data.get("minute", "0")),
            hour=str(data.get("hour", "*")),
            day=str(data.get("day", "*")),
            month=str(data.get("month", "*")),
            weekday=str(data.get("weekday", "*")),
            timezone=str(data.get("timezone", "UTC")),
        )


@dataclass
class PaperclipSettings(ModelBase):
    default_system_prompt: str = (
        "Operate like Paperclip Zero. Treat the assigned work item as the current mission, "
        "stay concise, leave a clear result summary, and preserve continuity across runs."
    )
    default_project_name: str = ""

    @classmethod
    def model_validate(cls, data: dict | None):
        data = data or {}
        return cls(
            default_system_prompt=str(
                data.get("default_system_prompt", cls().default_system_prompt)
            ),
            default_project_name=str(data.get("default_project_name", "")),
        )


@dataclass
class EmployeeRecord(ModelBase):
    id: str
    name: str
    role: str = "general"
    reports_to: str | None = None
    project_name: str | None = None
    agent_profile: str = "agent0"
    default_prompt: str = ""
    schedule: EmployeeSchedule = field(default_factory=EmployeeSchedule)
    enabled: bool = True
    paused: bool = False
    last_run_at: str | None = None
    last_result_summary: str | None = None
    linked_context_id: str | None = None
    linked_scheduler_task_ids: list[str] = field(default_factory=list)

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            role=str(data.get("role", "general")),
            reports_to=data.get("reports_to"),
            project_name=data.get("project_name"),
            agent_profile=str(data.get("agent_profile", "agent0")),
            default_prompt=str(data.get("default_prompt", "")),
            schedule=EmployeeSchedule.model_validate(data.get("schedule")),
            enabled=bool(data.get("enabled", True)),
            paused=bool(data.get("paused", False)),
            last_run_at=data.get("last_run_at"),
            last_result_summary=data.get("last_result_summary"),
            linked_context_id=data.get("linked_context_id"),
            linked_scheduler_task_ids=list(data.get("linked_scheduler_task_ids", [])),
        )


@dataclass
class ApprovalRecord(ModelBase):
    id: str
    type: str
    status: str = "pending"
    requested_by: str = "user"
    requested_by_id: str | None = None
    title: str = ""
    summary: str = ""
    payload: dict = field(default_factory=dict)
    rule_id: str | None = None
    related_employee_id: str | None = None
    related_work_item_id: str | None = None
    resolution_note: str | None = None
    resolved_by: str | None = None
    resolved_at: str | None = None
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            type=str(data.get("type", "")),
            status=str(data.get("status", "pending")),
            requested_by=str(data.get("requested_by", "user")),
            requested_by_id=data.get("requested_by_id"),
            title=str(data.get("title", "")),
            summary=str(data.get("summary", "")),
            payload=dict(data.get("payload", {})),
            rule_id=data.get("rule_id"),
            related_employee_id=data.get("related_employee_id"),
            related_work_item_id=data.get("related_work_item_id"),
            resolution_note=data.get("resolution_note"),
            resolved_by=data.get("resolved_by"),
            resolved_at=data.get("resolved_at"),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass
class GovernanceRule(ModelBase):
    id: str
    action: str
    scope_type: str = "global"
    scope_id: str | None = None
    effect: str = "require_approval"
    conditions: dict = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            action=str(data.get("action", "")),
            scope_type=str(data.get("scope_type", "global")),
            scope_id=data.get("scope_id"),
            effect=str(data.get("effect", "require_approval")),
            conditions=dict(data.get("conditions", {})),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass
class BudgetPolicy(ModelBase):
    id: str
    scope_type: str = "company"
    scope_id: str | None = None
    metric: str = "billed_cents"
    window: str = "lifetime"
    limit: int | None = None
    soft_threshold: float = 0.8
    hard_threshold: float = 1.0
    enabled: bool = True
    pause_on_hard_stop: bool = True
    notify_on_soft_stop: bool = True
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def model_validate(cls, data: dict):
        raw_limit = data.get("limit")
        limit = None if raw_limit in (None, "") else int(raw_limit)
        return cls(
            id=str(data["id"]),
            scope_type=str(data.get("scope_type", "company")),
            scope_id=data.get("scope_id"),
            metric=str(data.get("metric", "billed_cents")),
            window=str(data.get("window", "lifetime")),
            limit=limit,
            soft_threshold=float(data.get("soft_threshold", 0.8)),
            hard_threshold=float(data.get("hard_threshold", 1.0)),
            enabled=bool(data.get("enabled", True)),
            pause_on_hard_stop=bool(data.get("pause_on_hard_stop", True)),
            notify_on_soft_stop=bool(data.get("notify_on_soft_stop", True)),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass
class CostLedgerEvent(ModelBase):
    id: str
    source_type: str = "external_adapter"
    adapter_id: str | None = None
    adapter_kind: str | None = None
    employee_id: str | None = None
    work_item_id: str | None = None
    project_name: str | None = None
    provider: str | None = None
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    billed_cents: int = 0
    occurred_at: str = ""
    metadata: dict = field(default_factory=dict)

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            source_type=str(data.get("source_type", "external_adapter")),
            adapter_id=data.get("adapter_id"),
            adapter_kind=data.get("adapter_kind"),
            employee_id=data.get("employee_id"),
            work_item_id=data.get("work_item_id"),
            project_name=data.get("project_name"),
            provider=data.get("provider"),
            model=data.get("model"),
            input_tokens=int(data.get("input_tokens", 0) or 0),
            output_tokens=int(data.get("output_tokens", 0) or 0),
            billed_cents=int(data.get("billed_cents", 0) or 0),
            occurred_at=str(data.get("occurred_at", "")),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class AdapterDefinition(ModelBase):
    id: str
    name: str
    type: str = "external_http"
    enabled: bool = True
    config: dict = field(default_factory=dict)
    capabilities: dict = field(default_factory=dict)
    last_health_status: str | None = None
    last_health_at: str | None = None
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            type=str(data.get("type", "external_http")),
            enabled=bool(data.get("enabled", True)),
            config=dict(data.get("config", {})),
            capabilities=dict(data.get("capabilities", {})),
            last_health_status=data.get("last_health_status"),
            last_health_at=data.get("last_health_at"),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )


@dataclass
class AdapterRun(ModelBase):
    id: str
    adapter_id: str
    employee_id: str | None = None
    work_item_id: str | None = None
    context_id: str | None = None
    run_id: str | None = None
    wake_reason: str | None = None
    comment_id: str | None = None
    approval_id: str | None = None
    webhook_event_id: str | None = None
    state: str = "queued"
    external_run_id: str | None = None
    session_key: str | None = None
    raw_status: str | None = None
    status_source: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    last_heartbeat_at: str | None = None
    summary: str | None = None
    error_excerpt: str | None = None
    result_json: dict = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            adapter_id=str(data.get("adapter_id", "")),
            employee_id=data.get("employee_id"),
            work_item_id=data.get("work_item_id"),
            context_id=data.get("context_id"),
            run_id=data.get("run_id"),
            wake_reason=data.get("wake_reason"),
            comment_id=data.get("comment_id"),
            approval_id=data.get("approval_id"),
            webhook_event_id=data.get("webhook_event_id"),
            state=str(data.get("state", "queued")),
            external_run_id=data.get("external_run_id"),
            session_key=data.get("session_key"),
            raw_status=data.get("raw_status"),
            status_source=data.get("status_source"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            last_heartbeat_at=data.get("last_heartbeat_at"),
            summary=data.get("summary"),
            error_excerpt=data.get("error_excerpt"),
            result_json=dict(data.get("result_json", {})),
            events=[dict(item) for item in data.get("events", []) if isinstance(item, dict)],
        )


@dataclass
class WorkItemRecord(ModelBase):
    id: str
    title: str
    description: str = ""
    status: str = "todo"
    priority: str = "medium"
    assignee_employee_id: str | None = None
    project_name: str | None = None
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
    last_run_at: str | None = None
    last_result_summary: str | None = None
    linked_context_id: str | None = None
    linked_scheduler_task_id: str | None = None

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            title=str(data.get("title", "")),
            description=str(data.get("description", "")),
            status=str(data.get("status", "todo")),
            priority=str(data.get("priority", "medium")),
            assignee_employee_id=data.get("assignee_employee_id"),
            project_name=data.get("project_name"),
            notes=str(data.get("notes", "")),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
            last_run_at=data.get("last_run_at"),
            last_result_summary=data.get("last_result_summary"),
            linked_context_id=data.get("linked_context_id"),
            linked_scheduler_task_id=data.get("linked_scheduler_task_id"),
        )


@dataclass
class RunSnapshot(ModelBase):
    id: str
    employee_id: str
    work_item_id: str
    scheduler_task_id: str
    source_type: str = "local_scheduler"
    adapter_id: str | None = None
    external_run_id: str | None = None
    context_id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    state: str = "running"
    summary: str | None = None
    error_excerpt: str | None = None

    @classmethod
    def model_validate(cls, data: dict):
        return cls(
            id=str(data["id"]),
            employee_id=str(data.get("employee_id", "")),
            work_item_id=str(data.get("work_item_id", "")),
            scheduler_task_id=str(data.get("scheduler_task_id", "")),
            source_type=str(data.get("source_type", "local_scheduler")),
            adapter_id=data.get("adapter_id"),
            external_run_id=data.get("external_run_id"),
            context_id=data.get("context_id"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            state=str(data.get("state", "running")),
            summary=data.get("summary"),
            error_excerpt=data.get("error_excerpt"),
        )


@dataclass
class PaperclipState(ModelBase):
    version: int = 6
    settings: PaperclipSettings = field(default_factory=PaperclipSettings)
    employees: list[EmployeeRecord] = field(default_factory=list)
    work_items: list[WorkItemRecord] = field(default_factory=list)
    runs: list[RunSnapshot] = field(default_factory=list)
    approvals: list[ApprovalRecord] = field(default_factory=list)
    governance_rules: list[GovernanceRule] = field(default_factory=list)
    budget_policies: list[BudgetPolicy] = field(default_factory=list)
    cost_ledger: list[CostLedgerEvent] = field(default_factory=list)
    adapters: list[AdapterDefinition] = field(default_factory=list)
    adapter_runs: list[AdapterRun] = field(default_factory=list)
    processed_webhook_ids: list[str] = field(default_factory=list)

    @classmethod
    def model_validate(cls, data: dict | None):
        data = data or {}
        return cls(
            version=int(data.get("version", 6)),
            settings=PaperclipSettings.model_validate(data.get("settings")),
            employees=[
                EmployeeRecord.model_validate(item)
                for item in data.get("employees", [])
            ],
            work_items=[
                WorkItemRecord.model_validate(item)
                for item in data.get("work_items", [])
            ],
            runs=[RunSnapshot.model_validate(item) for item in data.get("runs", [])],
            approvals=[
                ApprovalRecord.model_validate(item)
                for item in data.get("approvals", [])
            ],
            governance_rules=[
                GovernanceRule.model_validate(item)
                for item in data.get("governance_rules", [])
            ],
            budget_policies=[
                BudgetPolicy.model_validate(item)
                for item in data.get("budget_policies", [])
            ],
            cost_ledger=[
                CostLedgerEvent.model_validate(item)
                for item in data.get("cost_ledger", [])
            ],
            adapters=[
                AdapterDefinition.model_validate(item)
                for item in data.get("adapters", [])
            ],
            adapter_runs=[
                AdapterRun.model_validate(item)
                for item in data.get("adapter_runs", [])
            ],
            processed_webhook_ids=[
                str(item)
                for item in data.get("processed_webhook_ids", [])
                if str(item).strip()
            ],
        )

    @classmethod
    def model_validate_json(cls, text: str):
        return cls.model_validate(json.loads(text))
