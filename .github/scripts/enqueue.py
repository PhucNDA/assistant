#!/usr/bin/env python3
"""Keep queue.json (first in, first out) in step with the owner's paper-request issues, then commit and push.

  opened            add the paper
  edited, reopened  if the paper is listed in nocode.json (analysed, no code released) and the issue has a code
                    link: queue a code follow-up. An edit only counts if it changed the link.
                    Reopening without a code link means a question to discuss: nothing is queued.
                    Otherwise only update the code link of the entry that is already queued.

Issue text is read from the event file and treated as plain data; it never reaches a shell.
If another run pushed first, start again from the latest main.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path
OWNER, LABEL, QUEUE = 'PhucNDA', 'paper-request', Path('queue.json')
NOCODE = Path('nocode.json')  # written by build_site.py: issue number -> time of the last analysis

def field(body, name):
    m = re.search(rf'^### {name}[ \t]*\n(.*?)(?=^### |\Z)', (body or '').replace('\r', ''), re.S | re.M)
    v = m[1].strip() if m else ''
    return '' if v == '_No response_' else v

def url(s):
    m = re.match(r'https?://[^\s<>"|)]+', s)
    return m[0] if m else ''

def code_link(body):
    """The Code link field, else the first GitHub repository linked in the issue."""
    m = re.search(r'https?://github\.com/[\w.-]+/[\w.-]+', body or '')
    return url(field(body, 'Code link')) or (m[0] if m else '')

def entry(event):
    """Queue entry for an event, or None if it is not the owner's action on the owner's paper request."""
    issue = event['issue']
    if {issue['user']['login'], event['sender']['login']} != {OWNER} or LABEL not in [l['name'] for l in issue['labels']]: return None
    link = url(field(issue['body'], 'Paper link'))
    if not link: sys.exit(f'Issue #{issue["number"]} has no valid paper link; not queued.')
    prio = field(issue['body'], 'Priority').lower()
    return dict(issue=issue['number'], kind='paper', title=re.sub(r'^\s*\[Paper\]\s*', '', issue['title']).strip(), link=link,
                code=code_link(issue['body']), notes=field(issue['body'], 'Notes'),
                priority=prio if prio in ('low', 'normal', 'high') else 'normal', opened=issue['created_at'])

def update(e, action, now):
    """Apply the event to queue.json. Returns what changed, or '' for nothing."""
    q = json.loads(QUEUE.read_text())
    nocode = json.loads(NOCODE.read_text()) if NOCODE.exists() else {}
    mine = [x for x in q if x['issue'] == e['issue']]
    if not mine:
        q.append(e); done = 'Queue paper request'
    elif str(e['issue']) in nocode:
        pending = [x for x in mine if x.get('kind') == 'code' and x['opened'] > nocode[str(e['issue'])]]
        if pending:
            if not e['code'] or pending[-1].get('code') == e['code']: return ''
            pending[-1]['code'] = e['code']; done = 'Update code link of request'
        elif e['code'] and (action == 'reopened' or e['code'] != mine[-1].get('code', '')):
            q.append({**e, 'kind': 'code', 'opened': now}); done = 'Queue code follow-up for request'
        else: return ''
    elif e['code'] and mine[-1].get('code') != e['code']:
        mine[-1]['code'] = e['code']; done = 'Update code link of request'
    else: return ''
    q.sort(key=lambda x: (x['opened'], x['issue']))  # keeps FIFO order if runs finish out of order
    QUEUE.write_text(json.dumps(q, indent=1, ensure_ascii=False) + '\n')
    return done

def git(*a, check=True): return subprocess.run(['git', *a], check=check).returncode

def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    e = entry(event)
    if e is None: return print('Not a paper request from the owner; ignored.')
    git('config', 'user.name', 'github-actions[bot]')
    git('config', 'user.email', '41898282+github-actions[bot]@users.noreply.github.com')
    for i in range(8):
        git('fetch', '-q', 'origin', 'main'); git('reset', '-q', '--hard', 'origin/main')
        done = update(e, event['action'], event['issue']['updated_at'])
        if not done: return print(f'#{e["issue"]}: nothing to change.')
        git('add', str(QUEUE)); git('commit', '-q', '-m', f'{done} #{e["issue"]}')
        if git('push', '-q', 'origin', 'HEAD:main', check=False) == 0: return print(f'{done} #{e["issue"]}')
        time.sleep(1 + i)
    sys.exit('Could not push after 8 attempts.')

if __name__ == '__main__': main()
