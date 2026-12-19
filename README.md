# Task 1: Define Bounded Tools (Support Triage Agent, simulated)

Defines a small, fixed, read-only toolset and approval boundaries for a simulated support triage agent, then validates it on the supplied practice data.

## Contents

- `tool_contract.md`: the tool contract (main deliverable)
- `src/bounded_tools.py`: tool implementations and `call_tool()` guard
- `src/run_validation.py`: runs all cases and tests, writes evidence
- `data/`: `practice-data.csv`, `mock-input.json`, `data-dictionary.csv`, `validation-template.csv`
- `outputs/`: `triage_output.csv`, `validation.csv`, `validation_run_log.txt`

## Run it

```
python3 src/run_validation.py
```
Python 3 standard library only. Exit code 0 means all tests passed.

## Inputs

Only the supplied files (synthetic, fictional). 24 records, 5 fields: `case_id, intent, requested_action, role, expected_decision`. No credentials or personal data.

## Assumptions and decisions

1. The supplied data shows the decision depends on `requested_action`, not on `role`, so the policy is keyed on action (role is only checked for validity).
2. `change plan` is approval-gated for every role, including `owner`.
3. Default deny: unknown actions and unknown roles are denied.
4. Empty input is rejected with an error rather than filled in, per the learning guide.
5. The agent drafts approval requests only; a human approves. Nothing is executed.
6. `expected_decision` is hidden from `get_ticket` so the agent cannot read the answer.

## Validation

11 tests (template columns: expected, observed, pass/fail, evidence) in `outputs/validation.csv`, including a normal case, an empty-input case, a constraint violation, an approval boundary, unknown action/role, a blocked tool, an unknown case, an answer-leak check, and the call budget. Full practice run: 24/24 match `expected_decision`.

## Limitations

- Rules are a static whitelist, not learned or context-aware; intent is not used in the decision.
- Role does not change outcomes in the practice data, so role-based differences are untested.
- Small synthetic dataset (24 rows); results do not show real-world accuracy.
- No real ticketing system, authentication, or audit logging.
