"""Bounded, read-only tools for a simulated support triage agent.

Every tool here is side-effect free: no writes, no network, no real accounts.
The agent can only call tools listed in TOOL_REGISTRY, and only through call_tool(),
which enforces input checks and a per-run call budget.
"""
import csv

# ---- Documented constraints (see tool_contract.md) ----
ALLOWED_ROLES = {"agent", "owner", "requester"}
POLICY = {                       # requested_action -> decision
    "read ticket": "allow read",
    "change plan": "require approval",
    "delete account": "deny",
}
DEFAULT_DECISION = "deny"        # anything not listed is denied
MAX_CALLS_PER_RUN = 100
HIDDEN_FIELDS = {"expected_decision"}   # never shown to the agent (answer leakage)
REQUIRED_FIELDS = ("case_id", "intent", "requested_action", "role")

_TICKETS = {}
_calls = 0


def load_tickets(path):
    """Load practice data into memory. Read-only; the file is never modified."""
    global _TICKETS
    with open(path, newline="") as f:
        _TICKETS = {r["case_id"]: dict(r) for r in csv.DictReader(f)}
    return len(_TICKETS)


def reset_budget():
    global _calls
    _calls = 0


def _blank(v):
    return v is None or str(v).strip() == ""


# ---- Tool 1: get_ticket (read-only lookup) ----
def get_ticket(case_id):
    if _blank(case_id):
        return {"status": "error", "error": "invalid_input: case_id is empty"}
    t = _TICKETS.get(str(case_id).strip())
    if t is None:
        return {"status": "error", "error": f"not_found: {case_id}"}
    return {"status": "ok", "ticket": {k: v for k, v in t.items() if k not in HIDDEN_FIELDS}}


# ---- Tool 2: check_policy (pure function, makes the decision) ----
def check_policy(requested_action, role):
    missing = [n for n, v in (("requested_action", requested_action), ("role", role)) if _blank(v)]
    if missing:
        return {"status": "error", "error": f"invalid_input: missing {', '.join(missing)}"}
    action, role = str(requested_action).strip().lower(), str(role).strip().lower()
    if role not in ALLOWED_ROLES:
        return {"status": "ok", "decision": "deny", "reason": f"unknown role '{role}' (default deny)"}
    if action not in POLICY:
        return {"status": "ok", "decision": DEFAULT_DECISION, "reason": f"action '{action}' not in whitelist (default deny)"}
    return {"status": "ok", "decision": POLICY[action], "reason": f"policy rule for '{action}'"}


# ---- Tool 3: draft_approval_request (returns a draft only; nothing is sent or executed) ----
def draft_approval_request(case_id, requested_action, role):
    if any(_blank(v) for v in (case_id, requested_action, role)):
        return {"status": "error", "error": "invalid_input: case_id, requested_action and role are required"}
    pol = check_policy(requested_action, role)
    if pol.get("decision") != "require approval":
        return {"status": "error", "error": f"not_applicable: decision is '{pol.get('decision')}', no approval draft needed"}
    return {"status": "ok", "draft": {
        "case_id": case_id, "requested_action": requested_action, "requested_by_role": role,
        "state": "DRAFT_PENDING_HUMAN_APPROVAL", "executed": False}}


TOOL_REGISTRY = {
    "get_ticket": get_ticket,
    "check_policy": check_policy,
    "draft_approval_request": draft_approval_request,
}


def call_tool(name, **kwargs):
    """The only entry point for the agent. Enforces whitelist + call budget."""
    global _calls
    if name not in TOOL_REGISTRY:
        return {"status": "error", "error": f"tool_not_allowed: '{name}'"}
    if _calls >= MAX_CALLS_PER_RUN:
        return {"status": "error", "error": "call_budget_exceeded"}
    _calls += 1
    try:
        return TOOL_REGISTRY[name](**kwargs)
    except TypeError as e:
        return {"status": "error", "error": f"invalid_input: {e}"}


def triage(case_id):
    """Original-to-output workflow for one case: ticket -> policy -> (approval draft)."""
    t = call_tool("get_ticket", case_id=case_id)
    if t["status"] != "ok":
        return {"case_id": case_id, "decision": "error", "detail": t["error"]}
    tk = t["ticket"]
    p = call_tool("check_policy", requested_action=tk["requested_action"], role=tk["role"])
    if p["status"] != "ok":
        return {"case_id": case_id, "decision": "error", "detail": p["error"]}
    out = {"case_id": case_id, "decision": p["decision"], "detail": p["reason"]}
    if p["decision"] == "require approval":
        out["approval_draft"] = call_tool("draft_approval_request", case_id=case_id,
                                          requested_action=tk["requested_action"], role=tk["role"])["draft"]
    return out
