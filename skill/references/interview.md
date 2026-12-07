# Adaptive grill-me interview

The interview is a decision process, not a mandatory questionnaire. Before asking, read the existing concise state and applicable project constraints. Classify answers as verified, user-confirmed, assumed (reversible), or open. Never disclose secrets or request credential values. Challenge the user's proposal when a cheaper, safer or simpler route achieves the same goal. Explain the trade-off and recommend one option. Ask one high-impact question per response; continue only as needed. Within an approved milestone, proceed on reversible assumptions; stop for consequential uncertainty, required approvals, or the agreed major milestone boundary.

Decision sequence (skip settled or irrelevant branches):
1. Goal: what outcome, deliverables, users, and non-goals? What observable tests define done? What is explicitly out of scope?
2. Baseline: existing project or greenfield? Languages, runtime, OS, hardware, toolchain versions, build/test entry points, dependencies, repo structure and existing tools/skills. Discover local facts rather than asking for facts already in files.
3. Constraints: performance, compatibility, safety, data integrity, security, offline operation, licenses, resource budgets, target access, permissions, rollback and confidentiality. Distinguish lab and production. Do not assume permission to install, change credentials, access remote systems, flash or destroy data.
4. Strategy: what architecture or approach best meets acceptance? Identify alternatives and risky assumptions. Ask only about material unresolved choices. For a small fix, use the current architecture unless evidence says otherwise.
5. Tool plan: which existing scripts, build tools, test harness, log parsers, source navigation, docs or domain skills help? Verify availability with bounded local checks. Which repeated operations can be deterministic? Which need model reasoning? Avoid installing plugins or adding services without authorization.
6. Agent plan: identify independent workstreams, dependency graph, write ownership, expected output and tests. Which can use a verified lower-cost model, which require stronger review, which should remain serial? Check actual native agent/model availability, user allowance and risk. No subagent is required if it adds overhead.
7. Execution contract: use milestone autonomy, adaptive delegation and significant independent review as defaults; agree on major milestone boundaries, approval points, acceptance tests, stop/escalation conditions, state location and final deliverables. Do not re-ask the three default preferences unless the project requires a different policy. No requirement to obtain approval for every routine reversible action when already within scope.

When enough is known, produce a compact plan (not a transcript):
- Goal and acceptance criteria; environment and constraints; open questions and assumptions.
- Dependency-ready work packages with owner/role, model tier (or script), inputs, expected output, verification and risk.
- Automation candidates and evidence paths; explicit approval and independent review gates; next action.
Use the existing project state or the bundled templates for new projects where warranted. Avoid copying entire source documents into the plan. Revisit only when goals, constraints or evidence materially change.

After agreement, create or reconcile concise project instructions under `project-instructions.md`; record the selected execution strategy and milestone approval gates. Durable changes only in instructions; live progress in status.
