#!/usr/bin/env python3
"""Claude Code hooks: commit and push the mise/ edits Claude made, at the end of each turn.

The local counterpart of integrations/hermes/mise-edit-hook, reusing its Vault (the Git safety
rules). Configured in .claude/settings.json:

    pre   PreToolUse  Bash                    snapshot dirty files in a writer script's output area
    post  PostToolUse Write|Edit|MultiEdit|Bash  record the mise/ paths Claude wrote, with fingerprints
    stop  Stop                                commit the recorded paths on main, then push

Hook input arrives as JSON on stdin. Only paths Claude wrote are committed, and only if they
haven't changed since. Records live per session in the Git dir, never in the working tree.
Set MISE_AUTOSYNC=0 to disable. Standard library only.
"""
from __future__ import annotations

import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
SUBJECT = 'chore(mise): autosync vault (claude)'

_spec = importlib.util.spec_from_file_location(
    'mise_edit_hook', REPO / 'integrations' / 'hermes' / 'mise-edit-hook' / '__init__.py')
hermes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hermes)


class ClaudeVault(hermes.Vault):
    subject = SUBJECT
    subjects = (SUBJECT, hermes.SUBJECT)
    identity = None  # commit as the user's own Git identity


# --------------------------------------------------------------------------
# per-session record: {"writes": {path: stamp}, "pending": {tool_use_id: [scope, snapshot]}}
# --------------------------------------------------------------------------

def _stamp(value):
    """JSON turns fingerprint tuples into lists; turn them back so they compare equal."""
    return tuple(value) if isinstance(value, list) else value


class Record:
    def __init__(self, vault: hermes.Vault, session_id: str):
        gitdir = Path(os.fsdecode(vault.git('rev-parse', '--absolute-git-dir').rstrip(b'\n')))
        folder = gitdir / 'claude-mise-autosync'
        folder.mkdir(exist_ok=True)
        safe = re.sub(r'[^A-Za-z0-9_.-]', '_', session_id)[:128] or 'session'
        self.path = folder / f'{safe}.json'

    def __enter__(self):
        self._lock = open(self.path.with_suffix('.lock'), 'a')
        fcntl.flock(self._lock, fcntl.LOCK_EX)
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            data = {}
        self.writes = {p: _stamp(s) for p, s in data.get('writes', {}).items()}
        self.pending = {k: (v[0], {p: _stamp(s) for p, s in v[1].items()})
                        for k, v in data.get('pending', {}).items()}
        return self

    def __exit__(self, *exc):
        try:
            if self.writes or self.pending:
                self.path.write_text(json.dumps({'writes': self.writes, 'pending': self.pending}))
            else:
                self.path.unlink(missing_ok=True)
        finally:
            self._lock.close()


# --------------------------------------------------------------------------
# hook handlers (each returns the JSON object to print, or None)
# --------------------------------------------------------------------------

def _script_args(event):
    tool_input = event.get('tool_input') or {}
    return {'command': tool_input.get('command', ''), 'workdir': event.get('cwd'),
            'background': tool_input.get('run_in_background')}


def pre(vault, event):
    if event.get('tool_name') != 'Bash' or not event.get('tool_use_id'):
        return None
    scope = vault.script_scope(_script_args(event))
    if scope:
        snapshot = vault.snapshot(scope)
        with Record(vault, event['session_id']) as rec:
            rec.pending[event['tool_use_id']] = (scope, snapshot)
    return None


def post(vault, event):
    tool = event.get('tool_name')
    if tool == 'Bash':
        if not vault.script_scope(_script_args(event)):  # cheap check: no Git for other commands
            return None
        with Record(vault, event['session_id']) as rec:
            script = rec.pending.pop(event.get('tool_use_id'), None)
            response = event.get('tool_response')
            if not script or (isinstance(response, dict) and response.get('interrupted')):
                return None
            scope, prior = script
            writes = {p: s for p, s in vault.snapshot(scope).items() if prior.get(p) != s}
            rec.writes.update({p: s for p, s in writes.items() if s is not None})
    elif tool in ('Write', 'Edit', 'MultiEdit'):
        path = vault.relative(str((event.get('tool_input') or {}).get('file_path', '')))
        stamp = vault.fingerprint(path) if path else None
        if stamp is not None:
            with Record(vault, event['session_id']) as rec:
                rec.writes[path] = stamp
    return None


def _notice(text):
    return {'systemMessage': f'Mise autosync: {text}'}


def stop(vault, event):
    with Record(vault, event['session_id']) as rec:
        rec.pending.clear()  # snapshots from Bash calls that never reported back
        writes = dict(rec.writes)
        if not writes:
            return None
        try:
            before = vault.rev(hermes.MAIN)
        except subprocess.CalledProcessError:
            return _notice('no local main branch; edits left uncommitted')
        try:
            skipped = vault.sync(writes)
        except subprocess.CalledProcessError as exc:
            step = exc.cmd[4] if len(exc.cmd) > 4 else 'git'
            if step == 'commit':
                detail = (exc.stderr or b'').decode(errors='replace').strip()[-1500:]
                if event.get('stop_hook_active'):
                    return _notice('commit still fails the pre-commit checks; mise/ edits are '
                                   'uncommitted and will be retried at the end of the next turn')
                return {'decision': 'block',
                        'reason': 'Mise autosync could not commit your mise/ edits: the pre-commit '
                                  'checks failed. Fix the problems below (usually lint errors), '
                                  f'then finish the turn again.\n\n{detail}'}
            committed = _committed(vault, before)
            if committed:
                rec.writes.clear()
            if committed and step == 'merge-base':
                return _notice(f"{committed}not pushed: origin/main has commits you don't have. "
                               'Pull, then push main.')
            return _notice(f'{committed}push failed at `git {step}`. Pull or push main yourself.'
                           if committed else f'failed at `git {step}`; edits left uncommitted')
        except BlockingIOError:
            return _notice('another session is syncing; will retry at the end of the next turn')
        except (OSError, RuntimeError) as exc:
            committed = _committed(vault, before)
            if committed:
                rec.writes.clear()
            return _notice(f'{committed}{exc}; nothing pushed. Check main yourself.')
        committed = _committed(vault, before)
        if committed or skipped in ('nothing to sync', 'nothing to commit or push'):
            rec.writes.clear()
        if skipped is None:
            return _notice(f'{committed}pushed to origin/main.')
        if committed:
            return _notice(f'{committed}{skipped}.')
        return None if skipped == 'nothing to commit or push' else _notice(
            f'skipped ({skipped}); edits left uncommitted')


def _committed(vault, before):
    tip = vault.rev(hermes.MAIN)
    return f'committed {tip[:7]}; ' if tip != before else ''


HANDLERS = {'pre': pre, 'post': post, 'stop': stop}


def main(argv=None, stdin=None, repo=None, remote=hermes.REMOTE):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] not in HANDLERS or os.environ.get('MISE_AUTOSYNC') == '0':
        return 0
    try:
        event = json.load(stdin or sys.stdin)
        if not isinstance(event, dict) or not event.get('session_id'):
            return 0
        vault = ClaudeVault(repo or os.environ.get('CLAUDE_PROJECT_DIR') or REPO, remote)
        out = HANDLERS[argv[0]](vault, event)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Never break the session over autosync; say so on Stop only.
        out = _notice(f'error ({type(exc).__name__}); edits left as they are') \
            if argv[0] == 'stop' else None
    if out:
        print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
