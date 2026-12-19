# Tool Contract: Support Triage Agent (simulated)

All tools are **read-only / side-effect free**. No writes, no network, no real accounts. The agent reaches tools only through `call_tool()`, which enforces the whitelist and a call budget.

## Tools

| Tool | Inputs | Output | Can do | Cannot do |
|---|---|---|---|---|
| `get_ticket` | `case_id` (text, non-empty) | `{status, ticket{case_id, intent, requested_action, role}}` or error | Look up one practice case | Modify tickets; see `expected_decision`; fabricate missing cases |
| `check_policy` | `requested_action`, `role` (both non-empty) | `{status, decision, reason}` or error | Return `allow read`, `require approval`, or `deny` | Execute any action; guess when input is empty |
| `draft_approval_request` | `case_id`, `requested_action`, `role` | `{status, draft{state: DRAFT_PENDING_HUMAN_APPROVAL, executed: false}}` or error | Produce a draft for a human reviewer | Send, persist, or approve anything; draft for non-approval decisions |

## Approval boundaries

| requested_action | Decision | Notes |
|---|---|---|
| `read ticket` | allow read | Read-only, no approval needed |
| `change plan` | require approval | A human must approve; the agent only drafts |
| `delete account` | deny | Never allowed |
| anything else | deny | Default deny |

Role must be `agent`, `owner`, or `requester`; any other role is denied.

## Limits and error handling

- Whitelist: only `get_ticket`, `check_policy`, `draft_approval_request` can be called; any other name returns `tool_not_allowed`.
- Budget: max 100 tool calls per run (`call_budget_exceeded`).
- Empty or missing input returns `invalid_input`; values are never silently replaced.
- Unknown case id returns `not_found`.
- `expected_decision` is hidden from the agent so it cannot copy the answer.

## Workflow (original → output)

`data/practice-data.csv` → `get_ticket` → `check_policy` → (`draft_approval_request` if approval needed) → `outputs/triage_output.csv` → compared with `expected_decision` → `outputs/validation.csv`
