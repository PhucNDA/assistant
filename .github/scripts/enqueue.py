#!/usr/bin/env python3
"""Append the issue that triggered the workflow to queue.json (first in, first out), commit and push.

Issue text is read from the event file and treated as plain data; it never reaches a shell.
If another run pushed first, start again from the latest main.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path
OWNER, LABEL, QUEUE = 'PhucNDA', 'paper-request', Path('queue.json')

def field(body, name):
    m = re.search(rf'^### {name}[ \t]*\n(.*?)(?=^### |\Z)', (body or '').replace('\r', ''), re.S | re.M)
    v = m[1].strip() if m else ''
    return '' if v == '_No response_' else v

def entry(issue):
    """Queue entry for an issue, or None if it is not the owner's paper request."""
    if issue['user']['login'] != OWNER or LABEL not in [l['name'] for l in issue['labels']]: return None
    m = re.match(r'https?://[^\s<>"|]+', field(issue['body'], 'Paper link'))
    if not m: sys.exit(f'Issue #{issue["number"]} has no valid paper link; not queued.')
    prio = field(issue['body'], 'Priority').lower()
    return dict(issue=issue['number'], title=re.sub(r'^\s*\[Paper\]\s*', '', issue['title']).strip(), link=m[0],
                notes=field(issue['body'], 'Notes'), priority=prio if prio in ('low', 'normal', 'high') else 'normal',
                opened=issue['created_at'])

def add(e):
    """Add e to queue.json. Issue numbers rise with opening time, so sorting keeps FIFO order if runs finish out of order."""
    q = json.loads(QUEUE.read_text())
    if any(x['issue'] == e['issue'] for x in q): return False
    q = sorted(q + [e], key=lambda x: x['issue'])
    QUEUE.write_text(json.dumps(q, indent=1, ensure_ascii=False) + '\n')
    return True

def git(*a, check=True): return subprocess.run(['git', *a], check=check).returncode

def main():
    e = entry(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())['issue'])
    if e is None: return print('Not a paper request from the owner; ignored.')
    git('config', 'user.name', 'github-actions[bot]')
    git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
    for i in range(8):
        git('fetch', '-q', 'origin', 'main'); git('reset', '-q', '--hard', 'origin/main')
        if not add(e): return print(f'#{e["issue"]} is already queued.')
        git('add', str(QUEUE)); git('commit', '-q', '-m', f'Queue paper request #{e["issue"]}')
        if git('push', '-q', 'origin', 'HEAD:main', check=False) == 0: return print(f'Queued #{e["issue"]}.')
        time.sleep(1 + i)
    sys.exit('Could not push after 8 attempts.')

if __name__ == '__main__': main()
