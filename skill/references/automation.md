# Deterministic automation playbook

Start with existing tools and scripts. Build new scripts only if work repeats, is expensive to inspect manually, or benefits from reproducibility. Prefer Python standard library, shell, ripgrep, compiler/test tools and native platform utilities. A one-off tiny task may be simpler directly. No new dependencies unless justified and authorized.

| Work | Prefer |
|---|---|
| Build/test loops | Existing test runner or a small bounded script with exact commands, exit codes and logs |
| UART/large log analysis | Stream parse event sequences, counts, timestamp deltas and first/last matching evidence; preserve original logs |
| File/firmware integrity | Hash manifests, size checks and deterministic comparisons |
| Config/table transforms | Parse structured formats; validate schema and round-trip; use explicit inputs and outputs |
| Repeated code investigation | Targeted symbol/search scripts, existing index or graph; verify against source |
| Model usage review | Local telemetry summaries, not full transcripts; measure only when useful |

Before writing automation: define inputs, outputs, error handling, dry-run behavior if applicable, exit codes and acceptance. Do not interpolate untrusted data into shell commands. No automatic elevation, deletion, uploads, secrets capture or remote state changes. Treat scripts as code requiring review. Use timeouts where suitable, bounded retry with backoff only for transient errors, and no retry for destructive/uncertain operations. Never hide failures. For repeated build/test capture, use `engineering.py run --log <new-path> -- <command> <args>` when appropriate; command execution is real, not a sandbox. It requires normal authorization and runs without shell interpretation; use existing shell scripts explicitly if needed. It preserves full output on disk, emits a bounded tail, reports exit code, and refuses to overwrite a log. Redact sensitive output before sharing or avoid using it for commands that expose secrets. Do not use a tail as sole evidence for a critical conclusion.

For logs, prefer the existing `codex_log_excerpt.py` if available; the bundled script also has `excerpt` for simple first/last matching lines and full count. For timing/sequence analysis write task-specific streaming parsers and validate with representative samples. Preserve unique failure classes; absence in a sample is not evidence of absence. For tests: report pass/fail/skip separately when available, inspect failed test details, run broader tests when dependencies or risk warrant. Do not loop model calls to calculate counts or reformat large known structures.

Keep automation project-local if project-specific, globally reusable only with explicit scope. No scheduled process, auto-install, hidden API use or automatic changes to global settings. Use existing project checkpoint and evidence folders. If scripts fail, report precise cause, fix and test; don't repeat identical failures.
