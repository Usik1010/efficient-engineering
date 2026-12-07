#!/usr/bin/env python3
"""Maintain only the skill-owned project instruction block. Dry run by default."""
import argparse
import difflib
import hashlib
from pathlib import Path
import re
import shutil
import sys
import time

START = '<!-- efficient-engineering:project-policy:'
END = '<!-- /efficient-engineering:project-policy -->'
REQUIRED = ('Objective and acceptance', 'Environment and tooling', 'Constraints and approvals', 'Build and verification', 'Automation and delegation', 'Project state')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('--policy', required=True, type=Path, help='Reviewed Markdown policy, without markers')
    p.add_argument('--target', choices=['codex','claude'], default='codex')
    p.add_argument('--apply', action='store_true')
    p.add_argument('--expected-sha256', help='Hash from dry run, required for apply (or MISSING)')
    a = p.parse_args()
    root = a.root.resolve(strict=True)
    if not root.is_dir(): raise ValueError('root must be directory')
    dst = root / ('AGENTS.md' if a.target == 'codex' else 'CLAUDE.md')
    if dst.is_symlink(): raise ValueError('refusing symlink')
    if a.target == 'codex' and (root/'AGENTS.override.md').exists(): raise ValueError('AGENTS.override.md exists; review effective instructions manually')
    body = a.policy.read_text(encoding='utf-8-sig').strip()+'\n'
    if START in body or END in body: raise ValueError('markers not allowed in input')
    for heading in REQUIRED:
        if not re.search(r'^#{1,6} '+re.escape(heading)+r'\s*$',body,re.M): raise ValueError('Missing heading: '+heading)
    old = dst.read_bytes() if dst.exists() else b''
    sha = hashlib.sha256(old).hexdigest() if dst.exists() else 'MISSING'
    print('Current SHA256:',sha)
    if a.apply and a.expected_sha256 != sha: raise ValueError('dry-run hash required or file changed; review again')
    s = old.decode('utf-8-sig').replace('\r\n','\n')
    if '\x00' in s: raise ValueError('not UTF-8 text')
    digest=hashlib.sha256(body.encode()).hexdigest()
    block=START+digest+' -->\n'+body+END+'\n'
    if START in s or END in s:
        if s.count(START)!=1 or s.count(END)!=1: raise ValueError('ambiguous markers')
        m=re.search(re.escape(START)+r'([0-9a-f]{64}) -->\n(.*?)'+re.escape(END)+r'\n?',s,re.S)
        if not m or hashlib.sha256(m[2].encode()).hexdigest()!=m[1]: raise ValueError('managed block was edited manually; reconcile manually')
        # Keep outside bytes exactly, including CRLF/BOM, by locating the original block.
        oldblock=m[0]; newline='\r\n' if b'\r\n' in old else '\n'
        bblock=oldblock.replace('\n',newline).encode()
        if old.count(bblock)!=1: raise ValueError('mixed newlines in managed block; reconcile manually')
        new=old.replace(bblock,block.replace('\n',newline).encode(),1)
    else:
        newline='\r\n' if b'\r\n' in old else '\n'
        sep=(newline*2).encode() if old else b''
        new=old+sep+block.replace('\n',newline).encode()
    if new==old: print('UNCHANGED'); return 0
    print(''.join(difflib.unified_diff(s.splitlines(True),new.decode('utf-8-sig').replace('\r\n','\n').splitlines(True),fromfile='current',tofile='proposed')))
    if not a.apply: print('DRY RUN: no writes'); return 0
    if dst.exists():
        if dst.read_bytes()!=old: raise ValueError('file changed; rerun dry run')
        backup=dst.with_name(dst.name+'.ee-'+str(time.time_ns())+'.bak'); shutil.copy2(dst,backup); print('Backup:',backup.name)
        # Exclusive lead ownership required; no concurrent edits during replacement.
        tmp=dst.with_name(dst.name+'.ee-'+str(time.time_ns())+'.tmp')
        try:
            with tmp.open('xb') as f: f.write(new)
            shutil.copymode(dst,tmp)
            if dst.read_bytes()!=old: raise ValueError('file changed; rerun dry run')
            tmp.replace(dst)
        finally:
            if tmp.exists(): tmp.unlink()
    else:
        with dst.open('xb') as f: f.write(new)
    print('UPDATED:',dst.name); return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,ValueError) as e: print('Error:',e,file=sys.stderr); sys.exit(2)
