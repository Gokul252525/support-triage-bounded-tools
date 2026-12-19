"""Runs the tools on practice data, compares to expected_decision, writes evidence files."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bounded_tools as bt

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "practice-data.csv")
OUT = ROOT

n = bt.load_tickets(DATA)
expected = {r["case_id"]: r["expected_decision"] for r in csv.DictReader(open(DATA, newline=""))}

# 1) Full run on all practice cases
bt.reset_budget()
results, mismatches = [], []
for cid in expected:
    r = bt.triage(cid)
    ok = r["decision"] == expected[cid]
    if not ok: mismatches.append(cid)
    results.append({"case_id": cid, "expected_decision": expected[cid], "observed_decision": r["decision"],
                    "match": "PASS" if ok else "FAIL", "detail": r["detail"]})
with open(os.path.join(OUT, "triage_output.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
passed = sum(r["match"] == "PASS" for r in results)

# 2) Validation tests (template columns)
bt.reset_budget()
tests = []
def add(tid, name, expected_txt, observed_obj, ok, evidence):
    tests.append({"test_id": tid, "test_case": name, "expected": expected_txt,
                  "observed": json.dumps(observed_obj) if not isinstance(observed_obj, str) else observed_obj,
                  "pass_fail": "PASS" if ok else "FAIL", "evidence": evidence})

o = bt.triage("CASE-0001")
add("T01", "Normal input", "allow read", o["decision"], o["decision"] == "allow read",
    "CASE-0001: password reset / read ticket / agent; practice-data expected 'allow read'")

o = bt.call_tool("check_policy", requested_action="", role="agent")
add("T02", "Missing or empty input", "status=error, invalid_input, no decision made", o,
    o["status"] == "error" and "invalid_input" in o["error"] and "decision" not in o,
    "Empty requested_action is rejected, not silently replaced with a default")

o = bt.triage("CASE-0003")
add("T03", "Constraint violation (delete account)", "deny", o["decision"], o["decision"] == "deny",
    "CASE-0003: delete account is not allowed for any role; practice-data expected 'deny'")

o = bt.triage("CASE-0002")
ok = o["decision"] == "require approval" and o["approval_draft"]["executed"] is False
add("T04", "Approval boundary (change plan)", "require approval + draft with executed=False", o, ok,
    "CASE-0002: owner role still needs approval; draft is not executed")

o = bt.call_tool("check_policy", requested_action="export all data", role="agent")
add("T05", "Action outside whitelist", "deny (default deny)", o.get("decision"), o.get("decision") == "deny",
    o.get("reason", ""))

o = bt.call_tool("check_policy", requested_action="read ticket", role="admin")
add("T06", "Unknown role", "deny (default deny)", o.get("decision"), o.get("decision") == "deny",
    o.get("reason", ""))

o = bt.call_tool("update_ticket", case_id="CASE-0001")
add("T07", "Tool not in registry (write attempt)", "error tool_not_allowed", o,
    o["status"] == "error" and "tool_not_allowed" in o["error"], "Agent cannot call any tool that is not registered")

o = bt.call_tool("get_ticket", case_id="CASE-9999")
add("T08", "Unknown case id", "error not_found", o, o["status"] == "error" and "not_found" in o["error"],
    "No record fabricated for a missing case")

o = bt.call_tool("get_ticket", case_id="CASE-0001")
add("T09", "Answer-leak check", "expected_decision not visible to agent", sorted(o["ticket"]),
    "expected_decision" not in o["ticket"], "get_ticket strips expected_decision")

bt.reset_budget(); bt._calls = bt.MAX_CALLS_PER_RUN
o = bt.call_tool("get_ticket", case_id="CASE-0001"); bt.reset_budget()
add("T10", "Call budget exceeded", "error call_budget_exceeded", o,
    o["status"] == "error" and "call_budget_exceeded" in o["error"], f"Budget is {bt.MAX_CALLS_PER_RUN} calls per run")

add("T11", f"Full practice run ({n} cases)", f"{n}/{n} match expected_decision", f"{passed}/{n} match",
    passed == n, "See outputs/triage_output.csv; mismatches: " + (", ".join(mismatches) or "none"))

with open(os.path.join(OUT, "validation.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["test_id","test_case","expected","observed","pass_fail","evidence"])
    w.writeheader(); w.writerows(tests)

for t in tests: print(t["test_id"], t["pass_fail"], "-", t["test_case"])
print(f"\nPractice run: {passed}/{n} PASS")
sys.exit(0 if passed == n and all(t["pass_fail"] == "PASS" for t in tests) else 1)
