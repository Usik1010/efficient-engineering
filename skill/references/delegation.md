# Delegation and model routing

Use native agent tools when exposed. A worker is not free: it may carry its own system/skill catalog, context, cache misses, tool calls and output. Compare expected total effort plus verification with a direct lead or deterministic script. Isolation may be worth the cost even when raw tokens increase. Parallelism reduces latency, not necessarily usage. Never claim exact subscription savings from model names.

| Role | Typical work | Model selection |
|---|---|---|
| Script | Parse logs, count, compare hashes, validate schemas, run tests, transform known formats | No model per iteration |
| Scout | Locate symbols, trace straightforward call paths, summarize bounded primary evidence | Verified economical model; escalate ambiguous findings |
| Worker | Small independent implementation/test changes with clear contracts | Verified capable economical model; stronger model for difficult work |
| Reviewer | Independent review, counterexamples, regression and security assessment | Strong model, high effort for high risk; no edits |
| Lead | Architecture, scope, approvals, integration, critical reasoning and acceptance | Keep current capable model/high effort when appropriate |

Codex profiles shipped separately: `ee_scout` (gpt-6-luna, medium), `ee_worker` (gpt-6-luna, high), `ee_reviewer` (gpt-6.2-sol, high). These IDs are consistent with models observed in the user's environment, not proof of future availability or allowance cost. Claude profiles: Haiku scout, Sonnet worker, Opus reviewer. Verify current availability and actual routing in the host; if not available, select a supported suitable model or execute directly. Never force a cheap model for a critical review or use a premium tier against existing approval rules. Do not change global model or effort.

Adaptive delegation is the default. Reassess at work-package boundaries, not after every command. Record the rationale briefly only for significant allocations.

Decision gate: (1) Is the task independent? (2) Can the worker receive bounded context without a fork? (3) Can results be verified cheaply? (4) Is its model suited to risk and complexity? (5) Is the benefit worth a separate agent startup? If not, use lead or script. Start with the minimum useful concurrent workers (often one or two); increase only for justified independent work. No mandatory concurrency or global caps. Respect host permissions and existing project roles. Avoid workers that recursively delegate or independently discover the entire project. Prefer reusing a worker if supported and context is still focused.

Work packet:
```
Task ID / objective:
Role / requested model tier / confirmed actual model if exposed:
Allowed files or read-only scope:
Inputs: exact paths/symbols, necessary excerpts, verified facts:
Constraints and prohibited actions:
Acceptance checks / evidence expected:
Return: concise findings, changed files, tests + exit status, evidence paths, uncertainty, next step.
Escalate on: unclear contract, permission need, conflict, safety risk, failing checks without progress.
```

Workers do not run the project interview or full startup skill. Read applicable local instructions and only relevant inputs. Read-only workers do not edit or run commands that alter state. Write workers own disjoint files; use isolated worktrees when appropriate and authorized, or serial handoff otherwise. No shared state edits, remote operations, privileged actions, deployment or security policy decisions. Lead reconciles changes, runs integration tests and retains authority. Reviewer reports findings with severity, path/symbol, concrete evidence, suggested verification and residual uncertainty; it does not silently fix code. Independent review is required for significant milestones and critical changes. Select a qualified strong reviewer with context independent of implementation decisions; give the acceptance contract, relevant changes, tests and primary evidence rather than the entire lead transcript. Fix material findings and retest; request targeted re-review when findings or risk warrant it. If no suitable independent reviewer is available, report the gate as unmet and obtain a user decision; do not silently substitute lead self-review.

Codex: use native custom agents from the configured agents directory when exposed; otherwise request the corresponding built-in role/model only if supported. Claude Code: use native Agent tool with the matching `ee-*` agent if exposed. Do not start external headless model processes as a fallback. A project's existing approved agent architecture takes precedence over these generic roles.

## Multiple coding workers

Split the approved milestone into a dependency graph. Freeze shared interfaces first, then assign independent packages to separate instances of `ee_worker` / `ee-worker` (e.g. parser, UI and tests against agreed contracts). Give each a unique task ID, exact write ownership and test scope; only spawn the currently ready independent packages. When host concurrency limits are reached, queue tasks; never change host caps silently. Shared headers, migrations, lockfiles and integration belong to one owner. Do not spawn many agents for a small serial change. If worktrees are justified, isolate changes and have lead integrate explicitly; non-Git projects use disjoint paths or serial execution. No worker creates additional agents. Lead captures task ID, native agent identifier, actual model if exposed, and corresponding verified rollout session ID when available. Native agent IDs may not match rollout IDs. Record unresolved mapping rather than guessing. Reuse a focused worker only if supported and beneficial. Collect compact outcomes; avoid full transcripts. Run integration tests and qualified review after convergence. Compare total observed effort against equivalent direct work before increasing concurrency. See `telemetry.md`.
