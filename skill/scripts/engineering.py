#!/usr/bin/env python3
"""Local deterministic helpers. Python 3.8+, stdlib only."""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def clip(s, n=240):
    return s if len(s) <= n else s[:n] + ' ... [clipped]'


def preflight(a):
    root = Path(a.root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('root must be a directory')
    print('Project:', root)
    for name in ('AGENTS.md', 'CLAUDE.md', 'PROJECT_STATE/STATUS.md', 'PROJECT_STATE/SYNC.md',
                 'PROJECT_STATE/ROADMAP.md', 'PROJECT_STATE/APPROVALS.md', '.git', '.ignore',
                 'Makefile', 'CMakeLists.txt', 'pyproject.toml', 'package.json', 'Cargo.toml'):
        if (root / name).exists():
            print('Present:', name)
    print('Tools on PATH:', ', '.join(n for n in ('python','python3','rg','git','cmake','make','ninja','rtk','node') if shutil.which(n)) or 'none of probe list')
    home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    for name in ('rg-discovery.ignore', 'tools/codex_log_excerpt.py', 'templates/project/AGENTS.template.md'):
        if (home / name).is_file():
            print('Optional helper:', home / name)
    print('Read-only local probe; no target, model or version availability verification.')
    return 0


def positive(x):
    n = int(x)
    if n < 1:
        raise argparse.ArgumentTypeError('must be positive')
    return n


def excerpt(a):
    rx = re.compile(a.pattern, re.I if a.ignore_case else 0)
    first, last = [], collections.deque(maxlen=a.matches // 2)
    count = 0
    with open(a.file, encoding=a.encoding, errors='replace') as f:
        for i, line in enumerate(f, 1):
            if rx.search(line):
                count += 1
                item = (i, clip(line.rstrip('\r\n'), a.width))
                if len(first) < (a.matches + 1) // 2:
                    first.append(item)
                else:
                    last.append(item)
    print('Matching lines:', count, '| Omitted:', count - len(first) - len(last))
    for i, line in first + list(last):
        print(f'{i}: {line}')
    print('Sample only; original file unchanged.')
    return 0


def run(a):
    cmd = a.command[1:] if a.command and a.command[0] == '--' else a.command
    if not cmd:
        raise ValueError('supply a command after --')
    # Windows .bat/.cmd may be interpreted by the OS even with shell=False.
    if os.name == 'nt':
        resolved = shutil.which(cmd[0]) or cmd[0]
        if Path(resolved).suffix.lower() in ('.bat', '.cmd'):
            raise ValueError('batch files require explicit reviewed shell invocation')
    log = Path(a.log).resolve()
    root = Path(a.root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('root must be a directory')
    with log.open('xb') as f:
        try:
            result = subprocess.run(cmd, cwd=root, stdout=f, stderr=subprocess.STDOUT, shell=False, timeout=a.timeout)
            rc = result.returncode
        except subprocess.TimeoutExpired:
            print('TIMEOUT: direct child terminated; descendants may remain. Inspect process state.', file=sys.stderr)
            rc = 124
        except OSError as exc:
            print('Launch failed:', exc, file=sys.stderr)
            rc = 126
    with log.open('rb') as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - a.tail_bytes))
        tail = f.read(a.tail_bytes).decode('utf-8', errors='replace')
    print(f'Exit: {rc} | Log: {log} | Bytes: {size} | Omitted leading bytes: {max(0,size-a.tail_bytes)}')
    print(tail)
    return rc if rc >= 0 else 128 - rc


def usage(a):
    # Heuristic: only root-matching session_meta, latest matching by mtime.
    # Do not emit transcript text, commands or paths outside the session filename.
    home = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    base = home / 'sessions'
    root = os.path.normcase(str(Path(a.root).resolve()))
    if not base.is_dir():
        print('No local Codex sessions directory; use native telemetry.'); return 0
    paths = sorted(base.rglob('rollout-*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True)
    found = 0
    for path in paths[:a.scan]:
        try:
            with path.open(encoding='utf-8') as f:
                meta = json.loads(f.readline())
                cwd = (meta.get('payload') or {}).get('cwd')
                if not cwd or os.path.normcase(str(Path(cwd).resolve())) != root:
                    continue
                last, peak, compactions, malformed, resets = None, 0, 0, 0, 0
                previous = None
                for line in f:
                    try: rec = json.loads(line)
                    except ValueError:
                        malformed += 1; continue
                    p = rec.get('payload') or {}
                    if rec.get('type') == 'compacted' or p.get('type') == 'context_compacted':
                        compactions += 1 # markers, not distinct compactions
                    if p.get('type') != 'token_count': continue
                    info = p.get('info') or {}
                    if not isinstance(info, dict): continue
                    v = info.get('total_token_usage')
                    if isinstance(v, dict):
                        cur = v.get('input_tokens', 0)
                        if previous is not None and cur < previous: resets += 1
                        previous = cur; last = v
                    peak = max(peak, (info.get('last_token_usage') or {}).get('input_tokens', 0))
            if last is None: continue
            print(path.name)
            inp = last.get('input_tokens',0); cached = last.get('cached_input_tokens',0)
            print(f'  last cumulative snapshot input={inp} cached={cached} uncached={inp-cached} output={last.get("output_tokens",0)} peak_request_input={peak} compact_markers={compactions} malformed={malformed} counter_resets={resets}')
            found += 1
            if found >= a.latest: break
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            print('Skipped unreadable or unsupported session:', path.name, type(exc).__name__, file=sys.stderr)
    if not found: print('No matching recorded cwd in scanned sessions.')
    print('Approximate local telemetry; exact cwd only, branched/worker records may differ, counters can reset, not quota costs. Prefer existing full audit for detailed investigation.')
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    s = sub.add_parser('preflight'); s.add_argument('--root', default='.'); s.set_defaults(fn=preflight)
    s = sub.add_parser('excerpt'); s.add_argument('file'); s.add_argument('--pattern', required=True); s.add_argument('--ignore-case', action='store_true'); s.add_argument('--matches', type=positive, default=8); s.add_argument('--width', type=positive, default=240); s.add_argument('--encoding', default='utf-8-sig'); s.set_defaults(fn=excerpt)
    s = sub.add_parser('run'); s.add_argument('--root', default='.'); s.add_argument('--log', required=True); s.add_argument('--tail-bytes', type=positive, default=4096); s.add_argument('--timeout', type=positive, default=None); s.add_argument('command', nargs=argparse.REMAINDER); s.set_defaults(fn=run)
    s = sub.add_parser('usage'); s.add_argument('--root', default='.'); s.add_argument('--latest', type=positive, default=3); s.add_argument('--scan', type=positive, default=100); s.set_defaults(fn=usage)
    a = p.parse_args()
    try: return a.fn(a)
    except (OSError, ValueError, re.error, LookupError) as e:
        print('Error:', e, file=sys.stderr); return 2

if __name__ == '__main__': sys.exit(main())
