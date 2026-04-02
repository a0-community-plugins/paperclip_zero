import { createStore } from "/js/AlpineStore.js";
import { callJsonApi } from "/js/api.js";
import { openModal } from "/js/modals.js";
import {
  toastFrontendError,
  toastFrontendSuccess,
} from "/components/notifications/notification-store.js";
import { store as schedulerStore } from "/components/modals/scheduler/scheduler-store.js";

const STATE_API = "/plugins/paperclip_zero/state";
const EMPLOYEE_API = "/plugins/paperclip_zero/employee";
const APPROVALS_API = "/plugins/paperclip_zero/approvals";
const GOVERNANCE_API = "/plugins/paperclip_zero/governance";
const BUDGETS_API = "/plugins/paperclip_zero/budgets";
const ADAPTERS_API = "/plugins/paperclip_zero/adapters";
const WORK_ITEM_API = "/plugins/paperclip_zero/work_item";
const RUNS_API = "/plugins/paperclip_zero/runs";
const SETTINGS_API = "/plugins/paperclip_zero/settings";
const PRODUCT_NAME = "Paperclip Zero";

const GOVERNANCE_ACTION_OPTIONS = [
  { value: "create_employee", label: "Create Employee" },
  { value: "dispatch_work", label: "Dispatch Work" },
  { value: "invoke_employee", label: "Invoke Employee" },
  { value: "enable_adapter", label: "Enable Adapter" },
];

const GOVERNANCE_SCOPE_OPTIONS = [
  { value: "global", label: "Global" },
  { value: "project", label: "Project" },
  { value: "employee", label: "Employee" },
  { value: "work_item", label: "Work Item" },
  { value: "adapter", label: "Adapter" },
];

const GOVERNANCE_EFFECT_OPTIONS = [
  { value: "require_approval", label: "Require Approval" },
  { value: "allow", label: "Allow" },
  { value: "deny", label: "Deny" },
];

const BUDGET_SCOPE_OPTIONS = [
  { value: "company", label: "Company" },
  { value: "project", label: "Project" },
  { value: "employee", label: "Employee" },
  { value: "work_item", label: "Work Item" },
];

const BUDGET_METRIC_OPTIONS = [
  { value: "billed_cents", label: "Billed Cents" },
  { value: "input_tokens", label: "Input Tokens" },
  { value: "output_tokens", label: "Output Tokens" },
  { value: "total_tokens", label: "Total Tokens" },
];

const BUDGET_WINDOW_OPTIONS = [
  { value: "lifetime", label: "Lifetime" },
  { value: "calendar_month_utc", label: "Calendar Month (UTC)" },
];

const ADAPTER_TYPE_OPTIONS = [
  { value: "local_scheduler", label: "Local Scheduler" },
  { value: "http", label: "HTTP" },
  { value: "process", label: "Process" },
  { value: "openai_codex", label: "OpenAI Codex" },
  { value: "claude_code", label: "Claude Code" },
  { value: "shell_process", label: "Shell Process" },
  { value: "claude_local", label: "Claude Local" },
  { value: "codex_local", label: "Codex Local" },
  { value: "cursor_local", label: "Cursor Local" },
  { value: "cursor_cloud", label: "Cursor Cloud" },
  { value: "gemini_local", label: "Gemini Local" },
  { value: "opencode_local", label: "OpenCode Local" },
  { value: "hermes_local", label: "Hermes Local" },
  { value: "pi_local", label: "Pi Local" },
  { value: "openclaw_gateway", label: "OpenClaw Gateway" },
];

const ADAPTER_CONTRACTS = {
  local_scheduler: {
    execution_mode_label: "Control Plane",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Scheduler State",
    session_continuity_label: "Persistent",
  },
  http: {
    execution_mode_label: "Remote Http",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Phone Home",
    session_continuity_label: "Runtime Managed",
  },
  process: {
    execution_mode_label: "Local Process",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Stdout",
    session_continuity_label: "Fresh Per Run",
  },
  openai_codex: {
    execution_mode_label: "Remote Api",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Phone Home",
    session_continuity_label: "Runtime Managed",
  },
  claude_code: {
    execution_mode_label: "Remote Api",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Phone Home",
    session_continuity_label: "Runtime Managed",
  },
  shell_process: {
    execution_mode_label: "Remote Process",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Phone Home",
    session_continuity_label: "Runtime Managed",
  },
  claude_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Ephemeral",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  codex_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  cursor_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  cursor_cloud: {
    execution_mode_label: "Remote Api",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Webhook And Polling",
    session_continuity_label: "Persistent",
  },
  gemini_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  opencode_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  hermes_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  pi_local: {
    execution_mode_label: "Local Cli",
    skill_sync_mode_label: "Persistent",
    status_delivery_label: "Stdout",
    session_continuity_label: "Persistent",
  },
  openclaw_gateway: {
    execution_mode_label: "Remote Gateway",
    skill_sync_mode_label: "Unsupported",
    status_delivery_label: "Phone Home",
    session_continuity_label: "Runtime Managed",
  },
};

const MERMAID_CONFIG = {
  startOnLoad: false,
  securityLevel: "loose",
  theme: "base",
  fontSize: 10,
  flowchart: {
    useMaxWidth: true,
    htmlLabels: true,
    curve: "basis",
    diagramPadding: 4,
    nodeSpacing: 10,
    rankSpacing: 12,
    padding: 4,
  },
  themeVariables: {
    background: "#101520",
    primaryColor: "#111726",
    primaryTextColor: "#eef2ff",
    primaryBorderColor: "#32415d",
    lineColor: "#5f7dd9",
    tertiaryColor: "#1d263a",
    fontSize: "10px",
    fontFamily: "ui-sans-serif, system-ui, sans-serif",
  },
};

const ORG_DIAGRAM_MESSAGES = {
  empty: '<div class="paperclip-empty">No employees to render.</div>',
  loading: '<div class="paperclip-empty">Org diagram is loading.</div>',
  error: '<div class="paperclip-empty">Unable to render the org diagram right now.</div>',
};

function currentTimezone() {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
}

function byLabel(left, right) {
  const leftLabel = String(left.name || left.title || "");
  const rightLabel = String(right.name || right.title || "");
  return leftLabel.localeCompare(rightLabel);
}

function findById(items, itemId) {
  if (!itemId) {
    return null;
  }
  return items.find((item) => item.id === itemId) || null;
}

function escapeMermaidLabel(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\[/g, "(")
    .replace(/\]/g, ")")
    .replace(/\{/g, "(")
    .replace(/\}/g, ")");
}

function firstOrgEmployee(employees) {
  const topLevelEmployees = employees
    .filter((employee) => !employee.reports_to)
    .sort(byLabel);
  return topLevelEmployees[0] || [...employees].sort(byLabel)[0] || null;
}

function orgManagerId(employees, employee) {
  return findById(employees, employee.reports_to) ? employee.reports_to : "paperclip_zero_board";
}

function orgStatusClass(employee, selectedOrgEmployeeId) {
  if (employee.id === selectedOrgEmployeeId) {
    return "selected";
  }
  if (employee.paused) {
    return "paused";
  }
  if (employee.enabled === false) {
    return "disabled";
  }
  return "active";
}

function createEmployeeForm(employee = {}) {
  return {
    name: employee.name || "",
    role: employee.role || "general",
    reports_to: employee.reports_to || "",
    project_name: employee.project_name || "",
    agent_profile: employee.agent_profile || "agent0",
    default_prompt: employee.default_prompt || "",
    enabled: employee.enabled !== false,
    paused: employee.paused === true,
    schedule: {
      enabled: Boolean(employee.schedule?.enabled),
      minute: employee.schedule?.minute || "0",
      hour: employee.schedule?.hour || "*",
      day: employee.schedule?.day || "*",
      month: employee.schedule?.month || "*",
      weekday: employee.schedule?.weekday || "*",
      timezone: employee.schedule?.timezone || currentTimezone(),
    },
  };
}

function createWorkItemForm(workItem = {}) {
  return {
    id: workItem.id || "",
    title: workItem.title || "",
    description: workItem.description || "",
    status: workItem.status || "todo",
    priority: workItem.priority || "medium",
    assignee_employee_id: workItem.assignee_employee_id || "",
    project_name: workItem.project_name || "",
    notes: workItem.notes || "",
  };
}

function createGovernanceRuleForm(rule = {}) {
  return {
    id: rule.id || "",
    action: rule.action || "create_employee",
    scope_type: rule.scope_type || "global",
    scope_id: rule.scope_id || "",
    effect: rule.effect || "require_approval",
    conditions: rule.conditions || {},
  };
}

function createBudgetPolicyForm(policy = {}) {
  const hasExistingPolicy = Boolean(policy.id);
  return {
    id: policy.id || "",
    scope_type: policy.scope_type || "company",
    scope_id: policy.scope_id || "",
    metric: policy.metric || "billed_cents",
    window: policy.window || "lifetime",
    limit: hasExistingPolicy ? (policy.limit ?? "") : 5000,
    soft_threshold: policy.soft_threshold ?? 0.8,
    hard_threshold: policy.hard_threshold ?? 1.0,
    enabled: policy.enabled !== false,
    pause_on_hard_stop: policy.pause_on_hard_stop !== false,
    notify_on_soft_stop: policy.notify_on_soft_stop !== false,
  };
}

function trimmedText(value) {
  return String(value || "").trim();
}

function prettyJsonString(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return "";
  }
  return JSON.stringify(value, null, 2);
}

function parseJsonObject(text, label) {
  const raw = trimmedText(text);
  if (!raw) {
    return {};
  }
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch (_error) {
    throw new Error(`${label} must be valid JSON.`);
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error(`${label} must decode to a JSON object.`);
  }
  return parsed;
}

function createAdapterForm(adapter = {}) {
  const config = adapter.config || {};
  return {
    id: adapter.id || "",
    name: adapter.name || "",
    type: adapter.type || "http",
    enabled: adapter.enabled !== false,
    config: {
      url: config.url || config.endpoint || "",
      headers_json: prettyJsonString(config.headers),
      command: config.command || "",
      cwd: config.cwd || "",
      env_json: prettyJsonString(config.env),
      model: config.model || "",
      promptTemplate: config.promptTemplate || "",
      timeoutSec: config.timeoutSec ?? "",
      graceSec: config.graceSec ?? "",
      webhook_token: config.webhook_token || "",
      webhook_secret: config.webhook_secret || "",
      maxTurnsPerRun: config.maxTurnsPerRun ?? "",
      dangerouslySkipPermissions: Boolean(config.dangerouslySkipPermissions),
      dangerouslyBypassApprovalsAndSandbox: Boolean(
        config.dangerouslyBypassApprovalsAndSandbox
      ),
      repository: config.repository || "",
      ref: config.ref || "",
      autoCreatePr: Boolean(config.autoCreatePr),
      branchName: config.branchName || "",
      pollIntervalSec: config.pollIntervalSec ?? "",
      paperclipPublicUrl: config.paperclipPublicUrl || "",
      enableWebhooks: config.enableWebhooks !== false,
    },
    capabilities: adapter.capabilities || {},
  };
}

function serializeAdapterForm(form) {
  const type = trimmedText(form.type) || "http";
  const config = {};
  const putText = (key, value) => {
    const nextValue = trimmedText(value);
    if (nextValue) {
      config[key] = nextValue;
    }
  };
  const putNumber = (key, value) => {
    if (value === "" || value === null || value === undefined) {
      return;
    }
    config[key] = Number(value);
  };

  putText("url", form.config.url);
  putText("command", form.config.command);
  putText("cwd", form.config.cwd);
  putText("model", form.config.model);
  putText("promptTemplate", form.config.promptTemplate);
  putText("webhook_token", form.config.webhook_token);
  putText("webhook_secret", form.config.webhook_secret);
  putText("repository", form.config.repository);
  putText("ref", form.config.ref);
  putText("branchName", form.config.branchName);
  putText("paperclipPublicUrl", form.config.paperclipPublicUrl);
  putNumber("timeoutSec", form.config.timeoutSec);
  putNumber("graceSec", form.config.graceSec);
  putNumber("maxTurnsPerRun", form.config.maxTurnsPerRun);
  putNumber("pollIntervalSec", form.config.pollIntervalSec);

  if (trimmedText(form.config.headers_json)) {
    config.headers = parseJsonObject(form.config.headers_json, "Headers JSON");
  }
  if (trimmedText(form.config.env_json)) {
    config.env = parseJsonObject(form.config.env_json, "Env JSON");
  }
  if (form.config.autoCreatePr) {
    config.autoCreatePr = true;
  }
  if (form.config.enableWebhooks === false) {
    config.enableWebhooks = false;
  }
  if (form.config.dangerouslySkipPermissions) {
    config.dangerouslySkipPermissions = true;
  }
  if (form.config.dangerouslyBypassApprovalsAndSandbox) {
    config.dangerouslyBypassApprovalsAndSandbox = true;
  }

  return {
    id: form.id || "",
    name: trimmedText(form.name),
    type,
    enabled: form.enabled !== false,
    config,
    capabilities: form.capabilities || {},
  };
}

const model = {
  tab: "overview",
  loading: false,
  saving: false,
  employees: [],
  workItems: [],
  runs: [],
  approvals: [],
  governanceRules: [],
  budgetPolicies: [],
  costLedger: [],
  adapters: [],
  adapterRuns: [],
  adapterSummary: {
    total: 0,
    enabled: 0,
    external: 0,
    running: 0,
    states: {},
  },
  budgetSummary: {
    total_billed_cents: 0,
    policy_count: 0,
    states: { ok: 0, soft_warning: 0, hard_stop: 0, disabled: 0 },
    policies: [],
  },
  roleOptions: [],
  projectOptions: [],
  agentProfileOptions: [],
  adapterTypeOptions: ADAPTER_TYPE_OPTIONS,
  summary: {
    employee_count: 0,
    active_employee_count: 0,
    open_work_count: 0,
    blocked_work_count: 0,
    running_count: 0,
  },
  settings: {
    default_system_prompt: "",
    default_project_name: "",
  },
  employeeForm: createEmployeeForm(),
  workItemForm: createWorkItemForm(),
  governanceForm: createGovernanceRuleForm(),
  budgetPolicyForm: createBudgetPolicyForm(),
  adapterForm: createAdapterForm(),
  adapterValidation: null,
  selectedEmployeeId: "",
  selectedOrgEmployeeId: "",
  selectedRunId: "",
  selectedRun: null,
  selectedGovernanceRuleId: "",
  selectedBudgetPolicyId: "",
  selectedAdapterId: "",
  selectedAdapterRunId: "",
  queueFilter: "all",
  pollHandle: null,
  mermaidApi: null,
  orgDiagramVersion: 0,

  init() {
    this.loadState();
  },

  async openModal() {
    await openModal("/plugins/paperclip_zero/webui/main.html");
  },

  async onOpen() {
    await this.loadState();
    this.startPolling();
  },

  cleanup() {
    this.stopPolling();
  },

  startPolling() {
    this.stopPolling();
    this.pollHandle = setInterval(() => {
      void this.loadState(true);
    }, 4000);
  },

  stopPolling() {
    if (this.pollHandle) {
      clearInterval(this.pollHandle);
      this.pollHandle = null;
    }
  },

  setMermaid(mermaidApi) {
    if (!mermaidApi) {
      return;
    }
    this.mermaidApi = mermaidApi;
    this.mermaidApi.initialize(MERMAID_CONFIG);
    this.scheduleOrgDiagramRender();
  },

  scheduleOrgDiagramRender() {
    this.orgDiagramVersion += 1;
  },

  ensureOrgSelection() {
    const fallbackEmployee = firstOrgEmployee(this.employees);
    if (!fallbackEmployee) {
      this.selectedOrgEmployeeId = "";
      return;
    }
    if (!findById(this.employees, this.selectedOrgEmployeeId)) {
      this.selectedOrgEmployeeId = fallbackEmployee.id;
    }
  },

  ensureAdapterSelection() {
    const fallbackAdapter = this.adapters[0] || null;
    if (!fallbackAdapter) {
      this.selectedAdapterId = "";
      this.selectedAdapterRunId = "";
      return;
    }
    if (!findById(this.adapters, this.selectedAdapterId)) {
      this.selectedAdapterId = fallbackAdapter.id;
    }
    if (
      this.selectedAdapterRunId &&
      !findById(this.adapterRuns, this.selectedAdapterRunId)
    ) {
      this.selectedAdapterRunId = "";
    }
    const latestRun = this.latestAdapterRun(this.selectedAdapterId);
    if (!this.selectedAdapterRunId && latestRun) {
      this.selectedAdapterRunId = latestRun.id;
    }
  },

  async requestApi(endpoint, payload, fallbackMessage) {
    const response = await callJsonApi(endpoint, payload);
    if (!response.success) {
      throw new Error(response.error || fallbackMessage);
    }
    return response;
  },

  async refreshState() {
    await this.loadState(true);
  },

  async loadState(silent = false) {
    if (!silent) {
      this.loading = true;
    }
    try {
      const response = await this.requestApi(STATE_API, {}, `Failed to load ${PRODUCT_NAME} state.`);
      this.employees = response.employees || [];
      this.workItems = response.work_items || [];
      this.runs = response.runs || [];
      this.approvals = response.approvals || [];
      this.governanceRules = response.governance_rules || [];
      this.budgetPolicies = response.budget_policies || [];
      this.costLedger = response.cost_ledger || [];
      this.adapters = response.adapters || [];
      this.adapterRuns = response.adapter_runs || [];
      this.adapterSummary = response.adapter_summary || this.adapterSummary;
      this.budgetSummary = response.budget_summary || this.budgetSummary;
      this.roleOptions = response.role_options || [];
      this.projectOptions = response.project_options || [];
      this.agentProfileOptions = response.agent_profile_options || [];
      this.adapterTypeOptions = response.adapter_type_options || this.adapterTypeOptions;
      this.summary = response.summary || this.summary;
      this.settings = response.settings || this.settings;
      if (this.selectedRunId) {
        this.selectedRun = findById(this.runs, this.selectedRunId);
      }
      this.ensureOrgSelection();
      this.ensureAdapterSelection();
      if (
        this.selectedEmployeeId &&
        !findById(this.employees, this.selectedEmployeeId)
      ) {
        this.resetEmployeeForm();
      }
      if (
        this.selectedGovernanceRuleId &&
        !findById(this.governanceRules, this.selectedGovernanceRuleId)
      ) {
        this.resetGovernanceForm();
      }
      if (
        this.selectedBudgetPolicyId &&
        !findById(this.budgetPolicies, this.selectedBudgetPolicyId)
      ) {
        this.resetBudgetPolicyForm();
      }
      if (this.selectedAdapterId && !findById(this.adapters, this.selectedAdapterId)) {
        this.resetAdapterForm();
      }
      this.scheduleOrgDiagramRender();
    } catch (error) {
      if (!silent) {
        toastFrontendError(String(error), PRODUCT_NAME);
      }
    } finally {
      if (!silent) {
        this.loading = false;
      }
    }
  },

  get employeeOptions() {
    return [...this.employees]
      .sort(byLabel)
      .map((item) => ({ value: item.id, label: item.name }));
  },

  get reportOptions() {
    return this.employeeOptions.filter((option) => option.value !== this.selectedEmployeeId);
  },

  get filteredWorkItems() {
    if (this.queueFilter === "all") return this.workItems;
    return this.workItems.filter((item) => item.status === this.queueFilter);
  },

  get pendingApprovals() {
    return this.approvals.filter((approval) => approval.status === "pending");
  },

  get resolvedApprovals() {
    return this.approvals.filter((approval) => approval.status !== "pending");
  },

  get recentCostLedger() {
    return this.costLedger.slice(0, 8);
  },

  get recentAdapterRuns() {
    return this.adapterRuns.slice(0, 8);
  },

  get selectedAdapter() {
    return findById(this.adapters, this.selectedAdapterId) || this.adapters[0] || null;
  },

  get selectedAdapterRuns() {
    const adapterId = this.selectedAdapter?.id;
    if (!adapterId) {
      return [];
    }
    return this.adapterRuns.filter((run) => run.adapter_id === adapterId);
  },

  get selectedAdapterRun() {
    return (
      findById(this.selectedAdapterRuns, this.selectedAdapterRunId) ||
      this.selectedAdapterRuns[0] ||
      null
    );
  },

  get selectedAdapterTimeline() {
    return this.selectedAdapterRun?.events || [];
  },

  get orgRoster() {
    return [...this.employees].sort(byLabel).map((employee) => ({
      ...employee,
      manager_name: employee.reports_to ? this.employeeName(employee.reports_to) : "Board",
      report_count: this.directReports(employee.id).length,
    }));
  },

  get selectedOrgEmployee() {
    return this.findEmployee(this.selectedOrgEmployeeId);
  },

  get selectedOrgReports() {
    if (!this.selectedOrgEmployeeId) {
      return [];
    }
    return this.directReports(this.selectedOrgEmployeeId);
  },

  get selectedAdapterContract() {
    return (
      ADAPTER_CONTRACTS[this.adapterForm.type] ||
      ADAPTER_CONTRACTS.http
    );
  },

  get orgMermaidSource() {
    if (!this.employees.length) {
      return "";
    }

    const lines = [
      "flowchart TB",
      "classDef board fill:#1d2740,stroke:#6d8ee8,color:#f5f8ff,stroke-width:1.5px;",
      "classDef active fill:#111726,stroke:#33405b,color:#eef2ff,stroke-width:1px;",
      "classDef selected fill:#4a76ea,stroke:#a7c1ff,color:#ffffff,stroke-width:2px;",
      "classDef paused fill:#2a1d1b,stroke:#936153,color:#ffd9d2,stroke-width:1px;",
      "classDef disabled fill:#171b24,stroke:#4f5769,color:#b3bccd,stroke-width:1px;",
      'paperclip_zero_board["Board"]:::board',
    ];

    for (const employee of this.orgRoster) {
      const label = `${escapeMermaidLabel(employee.name)}<br/>${escapeMermaidLabel(employee.role)}`;
      const managerId = orgManagerId(this.employees, employee);
      const statusClass = orgStatusClass(employee, this.selectedOrgEmployeeId);

      lines.push(`${employee.id}["${label}"]`);
      lines.push(`${managerId} --> ${employee.id}`);
      lines.push(`class ${employee.id} ${statusClass};`);
      lines.push(`click ${employee.id} paperclipZeroSelectOrgNode "Focus ${escapeMermaidLabel(employee.name)}"`);
    }

    return lines.join("\n");
  },

  selectTab(tab) {
    this.tab = tab;
    if (tab === "org") {
      this.ensureOrgSelection();
      this.scheduleOrgDiagramRender();
    }
  },

  selectOrgEmployee(employeeId) {
    if (!findById(this.employees, employeeId)) {
      return;
    }
    this.selectedOrgEmployeeId = employeeId;
    this.scheduleOrgDiagramRender();
  },

  async renderOrgDiagram() {
    const container = document.querySelector("[data-paperclip-org-diagram]");
    if (!container) {
      return;
    }
    if (!this.employees.length) {
      container.innerHTML = ORG_DIAGRAM_MESSAGES.empty;
      return;
    }
    if (!this.mermaidApi) {
      container.innerHTML = ORG_DIAGRAM_MESSAGES.loading;
      return;
    }

    try {
      const diagramId = `paperclip-zero-org-${this.orgDiagramVersion}`;
      const { svg, bindFunctions } = await this.mermaidApi.render(diagramId, this.orgMermaidSource);
      container.innerHTML = svg;
      bindFunctions?.(container);

      const svgElement = container.querySelector("svg");
      if (svgElement) {
        svgElement.removeAttribute("height");
        svgElement.style.width = "min(34%, 210px)";
        svgElement.style.maxWidth = "100%";
        svgElement.style.height = "auto";
        svgElement.style.marginInline = "auto";
      }
    } catch (error) {
      console.error("Paperclip Zero org diagram render failed.", error);
      container.innerHTML = ORG_DIAGRAM_MESSAGES.error;
    }
  },

  findEmployee(employeeId) {
    return findById(this.employees, employeeId);
  },

  employeeName(employeeId) {
    return this.findEmployee(employeeId)?.name || "Unassigned";
  },

  directReports(employeeId) {
    return this.employees
      .filter((employee) => employee.reports_to === employeeId)
      .sort(byLabel);
  },

  employeeStatusLabel(employee) {
    if (employee.paused) return "paused";
    if (employee.enabled === false) return "disabled";
    return "ready";
  },

  employeeStatusClass(employee) {
    if (employee.paused) return this.statusClass("blocked");
    if (employee.enabled === false) return this.statusClass("todo");
    return this.statusClass("queued");
  },

  employeeProjectLabel(employee) {
    return employee.project_name || this.settings.default_project_name || "No project";
  },

  employeeProfileLabel(employee) {
    return employee.agent_profile || "agent0";
  },

  resetEmployeeForm() {
    this.employeeForm = createEmployeeForm();
    this.selectedEmployeeId = "";
  },

  editEmployee(employee) {
    this.selectedEmployeeId = employee.id;
    this.selectedOrgEmployeeId = employee.id;
    this.employeeForm = createEmployeeForm(employee);
    this.tab = "employees";
  },

  async saveEmployee() {
    this.saving = true;
    const action = this.selectedEmployeeId ? "update" : "create";
    const isUpdate = Boolean(this.selectedEmployeeId);
    try {
      const response = await this.requestApi(
        EMPLOYEE_API,
        {
          action,
          employee_id: this.selectedEmployeeId,
          employee: this.employeeForm,
        },
        "Failed to save employee."
      );

      if (response.status === "pending_approval") {
        toastFrontendSuccess("Employee request sent for approval.", PRODUCT_NAME);
        this.resetEmployeeForm();
        this.tab = "approvals";
      } else {
        const message = isUpdate ? "Employee updated." : "Employee created.";
        toastFrontendSuccess(message, PRODUCT_NAME);
        this.resetEmployeeForm();
      }

      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    } finally {
      this.saving = false;
    }
  },

  async deleteSelectedEmployee() {
    const employee = this.findEmployee(this.selectedEmployeeId);
    if (!employee) {
      return;
    }
    await this.deleteEmployee(employee);
  },

  async deleteEmployee(employee) {
    if (!window.confirm(`Delete ${employee.name}? Assigned work will be unassigned.`)) {
      return;
    }
    try {
      await this.requestApi(
        EMPLOYEE_API,
        {
          action: "delete",
          employee_id: employee.id,
        },
        "Failed to delete employee."
      );
      if (this.selectedEmployeeId === employee.id) {
        this.resetEmployeeForm();
      }
      if (this.selectedOrgEmployeeId === employee.id) {
        this.selectedOrgEmployeeId = "";
      }
      toastFrontendSuccess("Employee deleted.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async toggleEmployeePause(employee) {
    try {
      await this.requestApi(
        EMPLOYEE_API,
        {
          action: employee.paused ? "resume" : "pause",
          employee_id: employee.id,
        },
        "Failed to update employee state."
      );
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async invokeEmployee(employee) {
    try {
      await this.requestApi(
        EMPLOYEE_API,
        {
          action: "invoke",
          employee_id: employee.id,
        },
        "Failed to invoke employee."
      );
      toastFrontendSuccess("Employee invoked.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async approveApproval(approval) {
    try {
      await this.requestApi(
        APPROVALS_API,
        {
          action: "approve",
          approval_id: approval.id,
        },
        "Failed to approve request."
      );
      toastFrontendSuccess("Request approved.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async rejectApproval(approval) {
    const note = window.prompt("Optional rejection note", approval.resolution_note || "") || "";
    try {
      await this.requestApi(
        APPROVALS_API,
        {
          action: "reject",
          approval_id: approval.id,
          note,
        },
        "Failed to reject request."
      );
      toastFrontendSuccess("Request rejected.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  resetGovernanceForm() {
    this.governanceForm = createGovernanceRuleForm();
    this.selectedGovernanceRuleId = "";
  },

  editGovernanceRule(rule) {
    this.selectedGovernanceRuleId = rule.id;
    this.governanceForm = createGovernanceRuleForm(rule);
    this.tab = "governance";
  },

  async saveGovernanceRule() {
    this.saving = true;
    const isUpdate = Boolean(this.selectedGovernanceRuleId);
    try {
      await this.requestApi(
        GOVERNANCE_API,
        {
          action: "save",
          rule_id: this.selectedGovernanceRuleId,
          rule: this.governanceForm,
        },
        "Failed to save governance rule."
      );
      const message = isUpdate ? "Governance rule updated." : "Governance rule created.";
      toastFrontendSuccess(message, PRODUCT_NAME);
      this.resetGovernanceForm();
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    } finally {
      this.saving = false;
    }
  },

  async deleteGovernanceRule(rule) {
    if (!window.confirm(`Delete governance rule for ${rule.action}?`)) {
      return;
    }
    try {
      await this.requestApi(
        GOVERNANCE_API,
        {
          action: "delete",
          rule_id: rule.id,
        },
        "Failed to delete governance rule."
      );
      if (this.selectedGovernanceRuleId === rule.id) {
        this.resetGovernanceForm();
      }
      toastFrontendSuccess("Governance rule deleted.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  resetBudgetPolicyForm() {
    this.budgetPolicyForm = createBudgetPolicyForm();
    this.selectedBudgetPolicyId = "";
  },

  editBudgetPolicy(policy) {
    this.selectedBudgetPolicyId = policy.id;
    this.budgetPolicyForm = createBudgetPolicyForm(policy);
    this.tab = "budgets";
  },

  async saveBudgetPolicy() {
    this.saving = true;
    const isUpdate = Boolean(this.selectedBudgetPolicyId);
    try {
      await this.requestApi(
        BUDGETS_API,
        {
          action: "save",
          policy_id: this.selectedBudgetPolicyId,
          policy: this.budgetPolicyForm,
        },
        "Failed to save budget policy."
      );
      const message = isUpdate ? "Budget policy updated." : "Budget policy created.";
      toastFrontendSuccess(message, PRODUCT_NAME);
      this.resetBudgetPolicyForm();
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    } finally {
      this.saving = false;
    }
  },

  async deleteBudgetPolicy(policy) {
    if (!window.confirm(`Delete budget policy for ${policy.scope_type}?`)) {
      return;
    }
    try {
      await this.requestApi(
        BUDGETS_API,
        {
          action: "delete",
          policy_id: policy.id,
        },
        "Failed to delete budget policy."
      );
      if (this.selectedBudgetPolicyId === policy.id) {
        this.resetBudgetPolicyForm();
      }
      toastFrontendSuccess("Budget policy deleted.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  resetAdapterForm() {
    this.adapterForm = createAdapterForm();
    this.adapterValidation = null;
    this.selectedAdapterId = "";
    this.selectedAdapterRunId = "";
  },

  editAdapter(adapter) {
    this.selectAdapter(adapter.id);
  },

  selectAdapter(adapterId) {
    const adapter = findById(this.adapters, adapterId);
    if (!adapter) {
      return;
    }
    this.selectedAdapterId = adapter.id;
    this.selectedAdapterRunId = this.latestAdapterRun(adapter.id)?.id || "";
    this.adapterForm = createAdapterForm(adapter);
    this.adapterValidation = null;
    this.tab = "adapters";
  },

  selectAdapterRun(runId) {
    if (!findById(this.selectedAdapterRuns, runId)) {
      return;
    }
    this.selectedAdapterRunId = runId;
  },

  async validateAdapter() {
    try {
      const adapterPayload = serializeAdapterForm(this.adapterForm);
      const response = await this.requestApi(
        ADAPTERS_API,
        {
          action: "validate",
          adapter_id: this.selectedAdapterId,
          adapter: adapterPayload,
        },
        "Failed to validate adapter."
      );
      this.adapterValidation = response.report || null;
      if (response.report?.ok) {
        toastFrontendSuccess("Adapter contract validated.", PRODUCT_NAME);
      } else {
        toastFrontendError(
          (response.report?.errors || ["Adapter validation failed."]).join(" "),
          PRODUCT_NAME
        );
      }
      if (this.selectedAdapterId) {
        await this.refreshState();
      }
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async saveAdapter() {
    this.saving = true;
    const isUpdate = Boolean(this.selectedAdapterId);
    try {
      const adapterPayload = serializeAdapterForm(this.adapterForm);
      const response = await this.requestApi(
        ADAPTERS_API,
        {
          action: "save",
          adapter_id: this.selectedAdapterId,
          adapter: adapterPayload,
        },
        "Failed to save adapter."
      );

      if (response.status === "pending_approval") {
        toastFrontendSuccess("Adapter enablement sent for approval.", PRODUCT_NAME);
        this.resetAdapterForm();
        this.tab = "approvals";
      } else {
        const message = isUpdate ? "Adapter updated." : "Adapter created.";
        toastFrontendSuccess(message, PRODUCT_NAME);
        this.resetAdapterForm();
      }
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    } finally {
      this.saving = false;
    }
  },

  async deleteAdapter(adapter) {
    if (!window.confirm(`Delete adapter "${adapter.name}"?`)) {
      return;
    }
    try {
      await this.requestApi(
        ADAPTERS_API,
        {
          action: "delete",
          adapter_id: adapter.id,
        },
        "Failed to delete adapter."
      );
      if (this.selectedAdapterId === adapter.id) {
        this.resetAdapterForm();
      }
      toastFrontendSuccess("Adapter deleted.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  resetWorkItemForm() {
    this.workItemForm = createWorkItemForm();
  },

  editWorkItem(workItem) {
    this.workItemForm = createWorkItemForm(workItem);
    this.tab = "queue";
  },

  async saveWorkItem() {
    this.saving = true;
    const action = this.workItemForm.id ? "update" : "create";
    const isUpdate = Boolean(this.workItemForm.id);
    try {
      await this.requestApi(
        WORK_ITEM_API,
        {
          action,
          work_item_id: this.workItemForm.id || "",
          work_item: this.workItemForm,
        },
        "Failed to save work item."
      );
      const message = isUpdate ? "Work item updated." : "Work item created.";
      toastFrontendSuccess(message, PRODUCT_NAME);
      this.resetWorkItemForm();
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    } finally {
      this.saving = false;
    }
  },

  async deleteWorkItem(workItem) {
    if (!window.confirm(`Delete work item "${workItem.title}"?`)) {
      return;
    }
    try {
      await this.requestApi(
        WORK_ITEM_API,
        {
          action: "delete",
          work_item_id: workItem.id,
        },
        "Failed to delete work item."
      );
      if (this.workItemForm.id === workItem.id) {
        this.resetWorkItemForm();
      }
      toastFrontendSuccess("Work item deleted.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async runWorkItemAction(action, workItem, extra = {}) {
    try {
      await this.requestApi(
        WORK_ITEM_API,
        {
          action,
          work_item_id: workItem.id,
          ...extra,
        },
        `Failed to ${action} work item.`
      );
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async saveSettings() {
    try {
      await this.requestApi(
        SETTINGS_API,
        {
          action: "save",
          settings: this.settings,
        },
        "Failed to save settings."
      );
      toastFrontendSuccess("Settings updated.", PRODUCT_NAME);
      await this.refreshState();
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  async loadRun(runId) {
    this.selectedRunId = runId;
    try {
      const response = await this.requestApi(
        RUNS_API,
        { run_id: runId },
        "Failed to load run details."
      );
      this.selectedRun = response.run || null;
      this.tab = "runs";
    } catch (error) {
      toastFrontendError(String(error), PRODUCT_NAME);
    }
  },

  openSchedulerTask(taskId) {
    if (!taskId) return;
    if (schedulerStore?.showTaskDetail) {
      schedulerStore.showTaskDetail(taskId);
      return;
    }
    window.openModal("components/modals/scheduler/scheduler-modal.html");
  },

  priorityClass(priority) {
    return `paperclip-priority-${priority || "medium"}`;
  },

  statusClass(status) {
    return `paperclip-status-${status || "todo"}`;
  },

  governanceActionLabel(action) {
    return (
      GOVERNANCE_ACTION_OPTIONS.find((option) => option.value === action)?.label ||
      action ||
      "Unknown"
    );
  },

  governanceScopeLabel(rule) {
    if (!rule.scope_id) {
      return rule.scope_type || "global";
    }
    return `${rule.scope_type}: ${rule.scope_id}`;
  },

  governanceEffectLabel(effect) {
    return (
      GOVERNANCE_EFFECT_OPTIONS.find((option) => option.value === effect)?.label ||
      effect ||
      "Unknown"
    );
  },

  adapterTypeLabel(type) {
    return (
      this.adapterTypeOptions.find((option) => option.value === type)?.label ||
      type ||
      "Unknown"
    );
  },

  latestAdapterRun(adapterId) {
    return this.adapterRuns.find((run) => run.adapter_id === adapterId) || null;
  },

  adapterLatestStateLabel(adapterId) {
    const run = this.latestAdapterRun(adapterId);
    if (!run) {
      return "Idle";
    }
    return this.adapterRunStateLabel(run.state);
  },

  adapterLastHeartbeatLabel(adapterId) {
    const run = this.latestAdapterRun(adapterId);
    if (!run) {
      return "No phone-home yet";
    }
    return run.last_heartbeat_at || run.finished_at || run.started_at || "Pending";
  },

  adapterSessionLabel(adapterId) {
    const run = this.latestAdapterRun(adapterId);
    if (!run) {
      return "Not established";
    }
    return run.session_key || run.run_id || "Not established";
  },

  adapterExternalRunLabel(adapterId) {
    const run = this.latestAdapterRun(adapterId);
    if (!run) {
      return "No external run";
    }
    return run.external_run_id || "No external run";
  },

  adapterLatestSummary(adapterId) {
    const run = this.latestAdapterRun(adapterId);
    if (!run) {
      return "";
    }
    return run.summary || run.error_excerpt || "";
  },

  adapterTimelineStateLabel(event) {
    return this.adapterRunStateLabel(event?.state);
  },

  adapterRunStateClass(state) {
    if (["failed", "cancelled", "timed_out"].includes(state)) return this.statusClass("blocked");
    if (state === "succeeded") return this.statusClass("done");
    return this.statusClass("running");
  },

  adapterRunStateLabel(state) {
    return state || "queued";
  },

  budgetStateClass(state) {
    if (state === "hard_stop") return this.statusClass("blocked");
    if (state === "soft_warning") return this.statusClass("in_progress");
    if (state === "disabled") return this.statusClass("todo");
    return this.statusClass("done");
  },

  budgetStateLabel(state) {
    if (state === "hard_stop") return "hard stop";
    if (state === "soft_warning") return "soft warning";
    return state || "ok";
  },

  formatBudgetValue(value, metric = "billed_cents") {
    if (value === null || value === undefined || value === "") return "Unlimited";
    if (metric === "billed_cents") {
      return `$${(Number(value) / 100).toFixed(2)}`;
    }
    return String(value);
  },

  approvalTitle(approval) {
    return approval.title || "Approval request";
  },

  approvalSummary(approval) {
    return approval.summary || "Awaiting board decision.";
  },

  governanceActionOptions: GOVERNANCE_ACTION_OPTIONS,
  governanceScopeOptions: GOVERNANCE_SCOPE_OPTIONS,
  governanceEffectOptions: GOVERNANCE_EFFECT_OPTIONS,
  budgetScopeOptions: BUDGET_SCOPE_OPTIONS,
  budgetMetricOptions: BUDGET_METRIC_OPTIONS,
  budgetWindowOptions: BUDGET_WINDOW_OPTIONS,
  adapterTypeOptions: ADAPTER_TYPE_OPTIONS,
};

export const store = createStore("paperclipZero", model);
