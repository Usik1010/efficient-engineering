#!/usr/bin/env python3
"""Install one skill and optional native agents; dry-run unless --apply."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import time

BASE = Path(__file__).resolve().parent
MARK = '<!-- efficient-engineering:startup:v1 -->'
END = '<!-- /efficient-engineering:startup:v1 -->'
BLOCK = '''
<!-- efficient-engineering:startup:v1 -->
## Efficient engineering workflow
For the lead agent, at the first meaningful engineering request of a new session, invoke the `efficient-engineering` skill once (resume existing state; interview only for substantial new or materially changed work). For trivial requests, answer directly. If a worker has a scoped assignment, skip the lead startup and follow the brief. During development apply the skill's script-first, selective delegation, verification and checkpoint rules; revisit only when scope or evidence changes. After context compaction restore the concise checkpoint, not the interview. Preserve all project approvals and safety rules. If the skill is unavailable, use existing engineering instructions and report the missing capability when relevant.
<!-- /efficient-engineering:startup:v1 -->
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target', choices=['codex','claude','both'], default='codex')
    p.add_argument('--codex-skill-root', choices=['legacy','agents'], default='legacy', help='legacy matches the observed Windows setup; agents matches current documentation')
    p.add_argument('--agents', action='store_true', help='install optional 3 model-specific role definitions per host')
    p.add_argument('--activate', action='store_true', help='append a short startup rule to global AGENTS.md / CLAUDE.md, preserving existing bytes')
    p.add_argument('--apply', action='store_true', help='actually write files')
    a = p.parse_args()
    home = Path.home()
    codex = Path(os.environ.get('CODEX_HOME') or home / '.codex')
    claude = Path(os.environ.get('CLAUDE_CONFIG_DIR') or home / '.claude')
    plans = []
    instructions = []
    for host in (['codex','claude'] if a.target == 'both' else [a.target]):
        if host == 'codex':
            skills = codex / 'skills' if a.codex_skill_root == 'legacy' else home / '.agents' / 'skills'
            other = home / '.agents' / 'skills' if a.codex_skill_root == 'legacy' else codex / 'skills'
            if (other / 'efficient-engineering').exists():
                raise ValueError('Duplicate skill exists in alternate Codex root: ' + str(other))
            cfg = codex
            instr = cfg / 'AGENTS.md'
        else:
            cfg = claude; skills = cfg / 'skills'; instr = cfg / 'CLAUDE.md'
        for f in sorted((BASE / 'skill').rglob('*')):
            if f.is_file() and '__pycache__' not in f.parts:
                plans.append((f, skills / 'efficient-engineering' / f.relative_to(BASE / 'skill')))
        if a.agents:
            for f in sorted((BASE / (host + '-agents')).iterdir()):
                if f.is_file(): plans.append((f, cfg / 'agents' / f.name))
        if a.activate: instructions.append(instr)
    # Detect all collisions before writing anything.
    conflicts = []
    for src, dst in plans:
        if dst.exists() and (not dst.is_file() or dst.read_bytes() != src.read_bytes()): conflicts.append(str(dst))
    for dst in instructions:
        if dst.exists():
            b = dst.read_bytes()
            if b.startswith((b'\xff\xfe', b'\xfe\xff')): conflicts.append(str(dst) + ' (UTF-16; append manually)'); continue
            try: s = b.decode('utf-8-sig')
            except UnicodeError: conflicts.append(str(dst) + ' (not UTF-8; append manually)'); continue
            if (MARK in s or END in s) and BLOCK.strip() not in s.replace('\r\n','\n'): conflicts.append(str(dst) + ' (modified startup block; review manually)')
    if conflicts: raise ValueError('Conflicts; no writes performed:\n' + '\n'.join(conflicts))
    print('APPLY' if a.apply else 'DRY RUN (add --apply to install)')
    for src, dst in plans:
        if dst.exists(): print('UNCHANGED:', dst); continue
        print('CREATE:', dst)
        if a.apply:
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open('xb') as f: f.write(src.read_bytes())
    for dst in instructions:
        old = dst.read_bytes() if dst.exists() else b''
        if MARK.encode() in old: print('STARTUP ALREADY ACTIVE:', dst); continue
        print('APPEND STARTUP:', dst)
        if a.apply:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                backup = dst.with_name(dst.name + '.ee-' + str(time.time_ns()) + '.bak')
                shutil.copy2(dst, backup); print('BACKUP:', backup)
            with dst.open('ab') as f: f.write(('\n' + BLOCK).encode('utf-8'))
    print('No hooks, model settings, permissions, plugins, projects or PATH changed.')
    return 0

if __name__ == '__main__':
    try: sys.exit(main())
    except (OSError, ValueError) as e: print('ERROR:', e, file=sys.stderr); sys.exit(2)
