# Environment optimizer and background feedback

Use this only for substantial engineering work when the environment is new, requirements changed, or measurement indicates waste. The lead owns setup; workers do not install tools, tune configuration or launch watchers. Existing approvals, air-gap rules and host security remain binding. No silent network access or tool installation.

## Audit and optimize

Run `python <skill>/scripts/environment.py audit --host codex` once during initial environment setup, or after a significant change. It reports tool presence (not authenticity), standalone skill copies, selected configuration values and whether hooks exist. No transcript or secret/config dump. Plugin cache directories are not active-skill evidence; verify the actual advertised catalog. Check executable identity/version and official sources before trusting installed tools. Reuse existing RTK/Ponytail/Graphify rather than install duplicates; use Ponytail only where simplification preserves functionality, Graphify on architecture queries where a current graph exists, and RTK for suitable routine commands only. Never compress critical evidence. Do not assume automatic RTK hooks work; verify a controlled command or use explicit invocation. Do not enable upstream hooks automatically.

Present a short tool/config proposal: measured baseline, expected mechanism, scope, risk, install source/version or commit, required network/permissions and rollback. Obtain explicit approval for global config changes and package installs. Skip setup in read-only tasks. No forced upgrades. Installation is opt-in, pinned and uses official sources; the package does not promise complete supply-chain verification. Review upstream dependencies and any externally fetched content before execution. In an air-gapped environment use approved offline artifacts; do not access the network.

### Install options

The following are templates; replace VERSION or SHA with a reviewed release or full 40-character commit ID. First omit `--apply`, review the output, then rerun the same command with `--apply` after approval. Use the installed script's actual path.

- RTK on Windows: `environment.py install --tool rtk --method winget --pin VERSION`. On Linux or when using Rust: `environment.py install --tool rtk --method cargo --pin SHA` (official Git source, not the unrelated crates.io package). Verify version, path and `rtk gain` on supported routine commands; stats are estimates, not quota. The wrapper does not enable hooks or edit PATH.
- Ponytail: `environment.py install --tool ponytail --host codex --pin SHA` (or `--host claude`). Fetches the official repository at the approved commit and copies only its `skills/ponytail` directory. It refuses duplicate local directories; verify actual skill discovery and plugin duplicates before applying. Upstream may change layout; stop on a mismatch. No lifecycle hooks.
- Graphify: `environment.py install --tool graphify --method uv --pin VERSION` (or `--method pipx`). Uses the official `graphifyy` package in an isolated tool environment. Then, only if no suitable global skill is installed, `environment.py register-graphify --host codex --root PROJECT` (or claude), separately reviewed and applied. This upstream command writes project integration files; inspect its diff afterwards. Do not automatically build or refresh a graph. Graph generation may use model inference or network depending on options; verify data policy and cost first.

Do not install all tools by default. Use `environment.py --help` and upstream documentation for version-specific caveats. Install prerequisites independently if needed; no privilege escalation is performed. Restore/uninstall a newly installed tool using the appropriate package manager after verifying no other user depends on it. Existing tools are never automatically removed. Global Claude settings remain untouched.

### Config changes (Codex only)

`python <skill>/scripts/environment.py config --compact 250000 --disable-fullstack`

This previews a narrow TOML change and prints old/new hashes. The 250K threshold was chosen for the observed 475K context model, not universally optimal. Verify the selected model context and existing profile/project overrides before applying. Disable the fullstack plugin only if present and not needed; measured startup A/B improvement was 2,211 input tokens in one setup. Do not disable embedded/security plugins without evidence. Use `--enable-fullstack` to re-enable. Options can be used individually. After explicit approval rerun with `--apply --expected-sha256 OLD_HASH`. The script backs up the original, verifies semantic changes are limited to selected keys and replaces the file. Close other config editors and reload the host afterwards. Refuses unsupported TOML syntax or changes since preview. For rollback, compare current file with backup and restore only the intended changes; do not blindly restore over later user edits. Reasoning effort, model, approvals, sandbox, hooks and hard output limits are not changed. Existing hard limits are only reported. Avoid universal context caps, forced compaction and model downgrades. Runtime validation required.

Official upstream sources: https://github.com/rtk-ai/rtk ; https://github.com/DietrichGebert/ponytail ; https://github.com/Graphify-Labs/graphify ; https://developers.openai.com/codex/config-reference . Recheck versions at time of use.

## Background feedback (Codex local telemetry)

This is a local Python process, not an AI agent. It does not make model/API calls, change settings, rewrite code, launch other agents or upload data. Opt-in once per substantial milestone or project; no service or automatic startup installation. Keep the manifest and reports in a private directory outside the repository, ideally under `$CODEX_HOME/efficient-engineering/monitor/<opaque-project-id>` (or user home). Use a verified explicit session manifest per `telemetry.md`; update it as workers start/finish. Use a baseline for interval reporting. Without verified exclusive counters or a complete manifest, totals remain unknown; do not infer cost from raw tokens.

Example (PowerShell; actual script path and private directory):

```powershell
$state = "$HOME\.codex\efficient-engineering\monitor\project-a"
python watch_usage.py start --state $state --manifest "$state\manifest.json" --baseline "$state\baseline.json"
python watch_usage.py status --state $state
python watch_usage.py stop --state $state
```

`watch --once` runs a synchronous sample for diagnostics; `watch` runs foreground. `start` spawns a detached local monitor and reports its PID; verify status, heartbeat and summary before claiming it runs. By default it samples at 120-second intervals, runs at most eight hours, only rereads mapped rollout logs when file metadata/manifest/baseline changes, and refuses a rollout over 128 MiB per file unless explicitly expanded. Full-file rescans on changes are a deliberate simple implementation; evaluate local overhead on very long sessions. A live partial write may make counters incomplete. `summary.json` contains role/task, intervals, peaks, call counts and feedback flags; `latest.json` contains detailed counters and top output sizes/line references, no transcript text. `status.json` records heartbeat/errors. An error means the latest summary may be stale. Use status before reading results; never interpret stale data as current. Stop via sentinel and verify lock removal. A stale lock after a crash is not reclaimed automatically; verify the process ended before removing it and any stop request. Do not kill a PID based on stale metadata. No cross-reboot persistence. Do not commit any generated telemetry. Windows process behavior and live agent IDs need host validation.

At meaningful development boundaries, the lead consumes the summary once, examines large-result references only when relevant, proposes improvements to delegation, script automation, search scope, output budgets or global config, and records the next experiment in project state. Use comparable accepted tasks, include review/rework and all agents, preserve critical evidence. No continuous model polling. A high peak is a review signal, not a command to compact. Background monitor supports Codex local JSONL only; Claude Code uses native metrics when exposed and does not run this watcher.
