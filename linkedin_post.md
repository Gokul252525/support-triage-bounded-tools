Task 1 done in my Agentic AI Development Internship with Swynex: defining bounded tools for a simulated support triage agent.

The idea: an agent should only be able to do what you explicitly allow. So I built:

• 3 read-only tools (get_ticket, check_policy, draft_approval_request)
• Approval boundaries: read = allowed, change plan = needs human approval, delete account = denied
• Default deny for unknown actions, roles, and tools
• Empty input is rejected, never silently filled in
• The agent can't see the expected answer, and has a call budget per run

Validation: 11 tests (normal, empty input, constraint violation, approval boundary and more), with 24/24 practice cases matching the expected decisions.

Biggest takeaway: safety comes from the boundaries you define before the agent runs, not from hoping it behaves.

Code and tool contract: [PASTE GITHUB LINK]

#AgenticAI #AIAgents #Python #SwynexTechnologies #Internship
