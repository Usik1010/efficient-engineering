# Efficient Engineering v1.3

A token-efficiency toolkit and engineering orchestration skill for Codex and optional Claude Code. Combines environment tuning, selective tool installation, milestone planning, native multi-agent delegation, deterministic scripts and local feedback. Core utilities use only Python standard library (Python 3.11+); optional third-party installations require approved network access and their own prerequisites. No background model calls or silent configuration changes.


## Architecture at a glance

```mermaid
flowchart TD
    A[First meaningful engineering request] --> B[Bounded local preflight]
    B --> C{Project state and scope}
    C -->|Trivial| D[Answer directly without preflight when known trivial]
    C -->|Existing| E[Resume verified state]
    C -->|Substantial new or changed| F[Adaptive Grill-Me interview]
    F --> G[Project instructions and milestone plan]
    E --> H[Approved milestone scope]
    G --> H
    H --> I{Route dependency-ready work}
    I -->|Deterministic| J[Local scripts]
    I -->|Independent| K[Scoped workers]
    I -->|Critical or coupled| L[Lead reasoning]
    J --> M[Integrate and test]
    K --> M
    L --> M
    M --> N{Acceptance tests pass?}
    N -->|No| I
    N -->|Yes| O[Qualified independent review when significant]
    O --> P{Review findings resolved?}
    P -->|No| I
    P -->|Yes| Q[Checkpoint and local usage report]
    Q --> R[User approval at major milestone boundary]
    R -->|Next milestone| H
```

For a known trivial request, skip preflight and the skill's detailed workflow entirely. For real development, operate autonomously within approved milestones, revisit only changed requirements, and stop for genuine blockers or required approvals.

## Capabilities

| Capability | Implementation |
|---|---|
| Project instructions | Lead creates and maintains concise root AGENTS.md / CLAUDE.md when warranted |
| Safe updates | Optional dry-run, checksum-guarded managed block and backups |
| Parallel coding workers | Multiple instances of the same worker role, disjoint ownership and dependency gates |
| Local telemetry | Per-session counters, model/effort, peak context, tool-output diagnostics |
| Milestone consumption | Snapshot subtraction, explicit attribution, conservative aggregation |
| Feedback | Adjust future work split using comparable accepted results, not assumptions |
| Environment optimizer | Audit, pinned optional tool installation, narrowly scoped approved TOML updates |
| Local background monitor | Opt-in periodic per-agent feedback without model inference |

## Operating defaults

- Milestone autonomy: autonomous development and testing inside an approved milestone; user approval at agreed major milestone boundaries. Consequential operations and material scope changes retain their own approvals.
- Adaptive delegation: script first, lead for tightly coupled or critical decisions, scoped economical workers when justified. No mandatory agent count or model downgrade.
- Significant independent review: qualified independent review before accepting major milestones or critical changes; routine low-risk changes use proportionate testing. Review findings must be resolved or explicitly dispositioned; an unavailable reviewer is an unmet gate, not a pass.

These defaults are in the shared skill and its on-demand references, not duplicated in the always-loaded startup block. The same policy applies to Codex and optional Claude Code. Explicit user/project constraints take precedence. v1.3 retains project instruction maintenance and adds opt-in environment optimization and background telemetry. No hooks or model changes.

If an earlier version was only downloaded or dry-run, use this package instead. If already installed, the installer intentionally refuses changed-file conflicts; do not delete or overwrite the installed version blindly. Back up the installed skill and compare files before upgrading. The startup block and native role files are unchanged from earlier versions.

## Install (Windows PowerShell)

Extract ZIP into Downloads. From the extracted `efficient-engineering` folder:

```powershell
cd "$HOME\Downloads\efficient-engineering"
python install.py --target codex --agents --activate
```

Review the dry run. If paths and roles are correct:

```powershell
python install.py --target codex --agents --activate --apply
```

The default is `$CODEX_HOME/skills` (or `~/.codex/skills`), matching the observed existing setup. Current Codex docs also list `~/.agents/skills`; if the skill isn't discovered after reload, remove the newly installed skill directory from the legacy root after checking it and use `--codex-skill-root agents` instead. Do not install in both roots. `--agents` is optional, and `--activate` appends a small marked rule to existing global instructions (backed up). No hooks or TOML settings are changed. The installer refuses conflicting files, leaves identical files alone, and never overwrites a skill/role. Run once with all intended flags; it can be rerun with the same options. On a partial filesystem failure, inspect output and rerun after resolving the error.

Reload VS Code (Ctrl+Shift+P, Developer: Reload Window), open a fresh Codex session. Verify skill appears in available skills; explicitly invoke `$efficient-engineering` if necessary (or select it using the UI). For a meaningful first task, the lead should do the preflight and decide whether to interview or resume. For a trivial request, it should not use tools or load the full skill. Skill invocation is instruction-driven, not a guaranteed lifecycle hook. If the host does not expose skill or native agents, use the existing instructions and direct work. The existing RTK hook remains unchanged.

Claude Code optional: run the same installer with `--target claude --agents --activate` (dry run) and then add `--apply`. Restart Claude Code and verify `/efficient-engineering` and `/agents`. This installs a separate copy of the same skill under `~/.claude/skills` (or the configured Claude directory), and appends the short startup rule to `CLAUDE.md`. Codex is unaffected. Do not add the full Codex AGENTS.md to Claude by default. Claude-specific model profiles differ; verify account access and whether project approval permits premium model use. No automatic model downgrade or additional API usage. Compatibility with both host formats is documented; live execution in either host has not been tested here.

## Role selection

| Role | Codex | Claude Code |
|---|---|---|
| Lead | Existing GPT-6.2 High or current approved model | Existing capable lead |
| Scout | ee_scout / gpt-6-luna medium | ee-scout / haiku |
| Worker | ee_worker / gpt-6-luna high | ee-worker / sonnet |
| Reviewer | ee_reviewer / gpt-6.2-sol high | ee-reviewer / opus |
| Deterministic work | Local scripts | Local scripts |

Model IDs are defaults to verify, not guaranteed available or cheaper on a subscription. Do not spawn agents merely because they exist. Use existing project roles if approved. The lead remains responsible for architecture, approvals, integration and acceptance. Reviewer profiles are read-only by instruction (Claude profiles also restrict tools); Codex role instructions are not a sandbox. Agent/profile configuration is optional; no global `max_threads`/depth settings changed. Existing project safety policies always win.

## Workflow

Session first meaningful task -> bounded local preflight -> resume existing state OR adaptive interview (one high-impact question at a time) -> task/tool/agent allocation -> develop/test/evaluate/fix -> independent review at significant milestones or critical changes -> checkpoint -> user acceptance at agreed major milestone boundaries. Repeat only where needed. New substantial projects may use `skill/references/PROJECT_PLAN.md` and `STATUS.md` if no equivalent exists; your existing global project templates are preserved. Existing projects keep existing state. No model loops for deterministic parsing or counting. Skill references are loaded only when relevant.

## Local script

`skill/scripts/engineering.py` uses Python 3.8+ standard library. Use the installed path or run from the extracted package. Examples:

```powershell
python skill/scripts/engineering.py preflight --root .
python skill/scripts/engineering.py excerpt uart.log --pattern 'error|panic|timeout' --ignore-case --matches 8
python skill/scripts/engineering.py run --root . --log build-check.log -- cmake --build build
python skill/scripts/engineering.py usage --root . --latest 3
```

`preflight` checks a fixed list of paths and PATH commands only; it does not enumerate source or connect to devices. `excerpt` returns first/last matching lines, total count and omissions; it does not inspect event context or prove absence, use the existing richer log tool when needed. `run` really runs an explicitly approved command, no shell by default, creates a new log and returns actual exit status with bounded tail. It does not sandbox commands or redact output; never use for secrets or unapproved operations. On timeout the direct child is stopped, descendants may persist. `usage` reads only local Codex session records with matching recorded cwd, reports last cumulative snapshot and reset/compaction markers; schema is unstable and no quota calculation is possible. Existing detailed audit script remains preferred. The separate v1.2 agent reporter below provides explicit Codex per-agent attribution and milestone deltas. No Claude usage parser supplied.

## Project instruction lifecycle

The correct Codex filename is `AGENTS.md` (plural). The skill creates project-specific instructions after the interview for substantial new projects when authorized. Existing user instructions and overrides are preserved. The lead keeps durable rules in the root file and evolving results in the project's authoritative state file. It updates only material durable changes (e.g. a build command, approved interface, test contract or safety requirement), not every turn. No modifications for read-only tasks. Changes to approvals or security policy require owner authorization. Native hosts may not reload instructions mid-session; the lead must communicate changed contracts to active agents.

```mermaid
flowchart TD
    A[Interview or verified durable change] --> B{Existing instruction file?}
    B -->|No| C[Create concise project policy]
    B -->|Yes| D[Reconcile existing instructions]
    C --> E[Draft project-specific block]
    D --> E
    E --> F[Preview diff and checksum]
    F --> G{Within authorized scope and no conflict?}
    G -->|No| H[Resolve conflict or seek approval]
    G -->|Yes| I[Create or update only managed block]
    I --> J[Record durable change; refresh applicable agent brief]
    K[Temporary progress or test result] --> L[Update status, not instructions]
```

Use `skill/references/project-policy.md` as a starting template, replacing placeholders with confirmed requirements. The optional maintenance helper validates the headings and preserves existing bytes outside the managed block; it cannot evaluate engineering correctness. Never pass an unreviewed policy or secrets. The lead owns this file exclusively.

```powershell
python skill/scripts/project_policy.py --root . --policy project-policy-draft.md
# Review diff and copy the printed current SHA256 (or MISSING).
python skill/scripts/project_policy.py --root . --policy project-policy-draft.md --apply --expected-sha256 HASH_FROM_PREVIEW
```

Use `--target claude` to maintain CLAUDE.md instead. It refuses conflicting overrides, manually edited managed blocks, stale hashes and symlinks. Existing instructions outside the block are preserved; backups may include sensitive project information, so keep them local and out of Git. Do not edit concurrently.

## Parallel workers: architecture and practical example

```mermaid
flowchart TD
    L[Lead: architecture, interfaces, approvals] --> D[Dependency graph and ownership]
    D --> S[Scout: focused source discovery]
    D --> W1[Worker A: parser implementation]
    D --> W2[Worker B: interface implementation]
    D --> W3[Worker C: independent test suite]
    S --> I[Lead: reconcile evidence and integrate]
    W1 --> I
    W2 --> I
    W3 --> I
    I --> T[Deterministic integration tests]
    T --> R[Qualified independent reviewer]
    R --> A[Acceptance and user milestone approval]
    T -->|Failure| D
    R -->|Material finding| D
```

The three workers are an illustrative allocation, not a mandatory count. Freeze shared interfaces first; for example, Worker A owns parser files, Worker B owns interface files, Worker C owns tests based on the agreed contract. Lead owns shared headers and integration. Spawn as many independent ready packages as justified by cost, quality and actual host concurrency limits. Queue blocked tasks, avoid nested agents, and never pass the entire lead history to each worker. Use stronger models for difficult work; the cheaper model is not guaranteed to use less quota. Record unique task and native agent identifiers and actual model when exposed. Native IDs may differ from rollout session IDs.

## Measure consumption during development

The skill uses deterministic telemetry at significant milestones, after substantial worker waves or when investigating unusually expensive work. It does not invoke extra model sessions merely to measure consumption. `agent_usage.py` reads local Codex rollout metadata and cumulative counters without printing source, prompts, command arguments or tool contents.

```mermaid
flowchart LR
    A[Lead rollout] --> D[Explicit session mapping]
    B[Worker rollouts] --> D
    C[Reviewer rollout] --> D
    D --> E[Baseline and end snapshots]
    E --> F[Per-session interval deltas]
    F --> G{Complete, non-overlapping records?}
    G -->|Yes, verified| H[Attributed total]
    G -->|No or unknown| I[Per-session report only]
    H --> J[Compare equivalent accepted work]
    I --> J
    J --> K[Adapt future automation and delegation]
```

### Usage workflow

1. Discover possible sessions for the current workspace (candidate IDs only):

   ```powershell
   python skill/scripts/agent_usage.py discover --root .
   ```

2. Copy `skill/references/usage-manifest.example.json` into a local file, replace example UUIDs with verified rollout IDs, and assign role/task labels. Initially set `complete` and `exclusive` false. Confirm attribution using host metadata rather than guessing from timestamps, filenames, models or cwd. Keep unresolved workers explicitly unknown in state. Capture baseline before substantial work:

   ```powershell
   python skill/scripts/agent_usage.py report --manifest usage-manifest.json --out baseline.json
   ```

3. Add mapped worker/reviewer sessions. For new sessions, set `new_since_baseline` true only if verified that their counters began within the measurement interval and include no inherited history. Keep all baseline sessions in the updated manifest. Then:

   ```powershell
   python skill/scripts/agent_usage.py report --manifest usage-manifest.json --baseline baseline.json --out milestone-end.json
   ```

4. Review actual per-agent input, cached input, uncached input, output, reasoning (subset of output), peak request context, tool calls, result characters, largest result locations, models, effort and counter-quality flags. Counter deltas are intervals; peak and tool diagnostics describe recorded lifetime. Missing data remains unknown. Aggregate appears only when the manifest is explicitly complete, every session has a valid interval and distinct non-overlapping counters are verified (including lead/child accounting). The script does not establish that exclusivity automatically. JSON reports can be inspected from regular PowerShell without Codex inference. Keep them local.

### Example consumption report (illustrative synthetic data, not a measured result)

| Task | Role | Input | Cached | Uncached | Output |
|---|---|---:|---:|---:|---:|
| M1 integration | Lead | 80,000 | 60,000 | 20,000 | 2,000 |
| M1 parser | Worker A | 40,000 | 20,000 | 20,000 | 1,500 |
| M1 tests | Worker B | 35,000 | 15,000 | 20,000 | 1,200 |
| M1 review | Reviewer | 20,000 | 10,000 | 10,000 | 800 |
| If non-overlap verified | Total | 175,000 | 105,000 | 70,000 | 5,500 |

A useful experiment compares a direct lead implementation with a comparable delegated implementation, including setup, worker work, lead integration, review, retries and final quality. Parallelism can reduce wall-clock time but increase tokens. Report unknown attribution instead of invented savings. Raw tokens are not subscription quota or dollar cost. For Claude Code use native per-agent usage information if exposed; this release does not parse Claude transcripts.

### Measured design basis

The following earlier Codex benchmarks informed the design; they are **not measurements of this skill**.

```mermaid
xychart-beta
    title "Startup input tokens (single plugin A/B)"
    x-axis [Enabled, Disabled]
    y-axis "Tokens" 0 --> 30000
    bar [27411, 25200]
```

```mermaid
xychart-beta
    title "Engineering benchmark (uncached input)"
    x-axis [Intermediate, Final]
    y-axis "Tokens" 0 --> 80000
    bar [76248, 48566]
```

The startup reduction was 8.07%; the later uncached input reduction was 36.3%, while total processed tokens **increased** by 9.4% (329,135 to 359,916). Cache conditions and tool behavior varied. No demonstrated quota savings.

## Environment optimization (v1.3)

```mermaid
flowchart TD
    A[Lead starts substantial project] --> B[Audit local environment]
    B --> C{Existing tools and configuration adequate?}
    C -->|Yes| F[Use existing tools]
    C -->|No| D[Propose pinned installs and narrow config changes]
    D --> E{User approves exact scope?}
    E -->|Yes| G[Apply with validation and backup]
    E -->|No| F
    G --> F
    F --> H[Measure comparable engineering work]
    H --> I[Inspect local background feedback at milestones]
    I --> J{Evidence justifies change?}
    J -->|Yes| D
    J -->|No| F
```

Three optional tools: [RTK](https://github.com/rtk-ai/rtk) for routine output compression, [Ponytail](https://github.com/DietrichGebert/ponytail) for the smallest complete change, and [Graphify](https://github.com/Graphify-Labs/graphify) for targeted code relationships. The optimizer detects existing executables and standalone skills; cached plugins are not proof of activation. It never installs everything automatically, upgrades existing tools, or activates hooks. Pinned versions/commits are chosen after checking upstream. Network installation and global configuration changes require approval. Read [environment.md](skill/references/environment.md) for all command templates, prerequisites and rollback. Python 3.11+ is required for TOML validation.

```powershell
python skill/scripts/environment.py audit --host codex
python skill/scripts/environment.py config --compact 250000 --disable-fullstack
# After reviewing the dry run and approving the exact change:
# python skill/scripts/environment.py config --compact 250000 --disable-fullstack --apply --expected-sha256 OLD_HASH
```

The compaction number is an example for the measured 475K context setup; do not blindly apply to a different model. Fullstack toggling requires an existing explicit plugin entry. Only selected keys change; existing permissions, reasoning, model, hooks and other plugins remain intact. Profile/project overrides can affect effective behavior. Rollback from a backup must preserve subsequent user changes.

### Optional tool installation (dry run first)

```powershell
python skill/scripts/environment.py install --tool rtk --method winget --pin VERSION
python skill/scripts/environment.py install --tool ponytail --host codex --pin FULL_COMMIT_SHA
python skill/scripts/environment.py install --tool graphify --method uv --pin VERSION
python skill/scripts/environment.py register-graphify --host codex --root PROJECT
```

Replace placeholders with verified upstream versions and paths; add `--apply` only after approval. RTK also supports pinned Cargo Git installation; Graphify supports pipx. Ponytail uses the skill-only distribution rather than plugin lifecycle hooks. Graphify project registration is a separate upstream operation; inspect its changes. No automatic graph generation.

## Local background feedback (v1.3)

```mermaid
flowchart LR
    A[Lead rollout] --> D[Local manifest]
    B[Worker rollouts] --> D
    C[Reviewer rollout] --> D
    D --> E[Python watcher]
    E --> F[Per-agent counters and alerts]
    F --> G[Lead reads concise summary at milestone]
    G --> H[Change next allocation or propose approved tuning]
    H --> D
```

Use `watch_usage.py start` to spawn an explicitly approved local monitor. It consumes no model inference, reads only mapped rollout histories, skips unchanged inputs, writes current JSON reports and exits on stop or duration limit (default 8h). The lead reads feedback at meaningful boundaries, not every command. No remote upload, hidden telemetry or auto-reconfiguration. Background process is opt-in, not a boot service; validate Windows lifecycle and mapping on real workloads.

```powershell
$state = "$HOME\.codex\efficient-engineering\monitor\project-a"
python skill/scripts/watch_usage.py start --state $state --manifest "$state\manifest.json" --baseline "$state\baseline.json"
python skill/scripts/watch_usage.py status --state $state
python skill/scripts/watch_usage.py stop --state $state
```

The manifest and baseline must already exist. Use `watch --once` for a synchronous test. Keep files private outside source control. The watcher never invents aggregate totals: incomplete or overlapping agent attribution remains unknown. Peak and call counts remain lifetime observations; token delta is per baseline. No subscription quota forecast. This implementation rescans changed files with a configurable per-file size guard; monitor runtime/disk overhead on long sessions. An error can leave a stale summary; inspect heartbeat and status. See [environment and telemetry reference](skill/references/environment.md) for full operational details.

## Verification and rollback

Run `python test_package.py` for the automated tests (installer, preflight, excerpts, execution, basic usage, managed instructions, per-agent reports, config safety, installation dry runs and watcher sampling). The tests use temporary synthetic files; native session activation, concurrent agent routing, live telemetry schemas and actual consumption savings remain unvalidated. First use the exact READY test in a fresh session to compare startup input, no tool calls expected. Then repeat the earlier Jetson assessment (read-only) and one unrelated project with a realistic scoped task. Compare uncached and cumulative input, calls, results, context, task quality, and failures. A lower model may not reduce subscription consumption; use measured results. No guaranteed savings or lossless routing. Avoid deliberately burning quota to validate compaction. If the skill increases overhead for trivial tasks, remove the startup rule and invoke manually.

Rollback: close/reload host; remove only the marked block from global AGENTS.md / CLAUDE.md (or restore the installer backup if no subsequent edits). Remove only the installed `efficient-engineering` skill folder and optional `ee_*` TOML / `ee-*` MD roles after verifying no later modifications. Never delete other skills, hooks, state or project files. Base installer does not mutate existing configuration other than the opt-in marked rule. The separate environment optimizer can change approved settings; restore those separately from its backup. Stop any watcher before removing the skill.

## Design basis and documentation

Earlier measured startup: 27,411 -> 25,200 input after disabling fullstack plugin (8.07%, single A/B); engineering benchmark: uncached 76,248 -> 48,566, total 329,135 -> 359,916; not proof of subscription savings. 250K compaction remains configured but unverified. RTK explicit invocation tested; automatic hook unresolved. This package preserves previous configuration and uses adaptive output budgets rather than hard caps.

Official format references (checked 2026-12-07):
- https://developers.openai.com/codex/skills
- https://developers.openai.com/codex/subagents
- https://developers.openai.com/codex/guides/agents-md
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/sub-agents
