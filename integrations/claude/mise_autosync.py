#!/usr/bin/env python3
"""Claude Code hooks: pull the vault before a turn first touches it, and commit and push the
mise/ edits Claude made at the end of each turn.

The local counterpart of integrations/hermes/mise-edit-hook, reusing its Vault (the Git safety
rules and Vault.pull()). Configured in .claude/settings.json:

    pre   PreToolUse  Read|Edit|Write|MultiEdit|Grep|Glob|Bash|Skill
                      1. first tool call of a turn that touches mise/ or the kitchen skills:
                         fast-forward main from origin (Vault.pull) and tell Claude what changed
                      2. Bash writer scripts: snapshot dirty files in the script's output area
    post  PostToolUse Write|Edit|MultiEdit|Bash  record the mise/ paths Claude wrote, with fingerprints
    stop  Stop                                commit the recorded paths on main, then push;
                                              clear the "pulled this turn" marker

Hook input arrives as JSON on stdin. Only paths Claude wrote are committed, and only if they
haven't changed since. Records and markers live per session in the Git dir, never in the
working tree. Tool calls that don't touch the knowledge base run no Git. The pull never blocks
a tool call. Set MISE_AUTOSYNC=0 to disable all of it (pull included). Standard library only.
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
import time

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
# first-touch pull
# --------------------------------------------------------------------------

KITCHEN_SKILLS = hermes.KITCHEN_SKILLS
# Bash commands mentioning any of these touch the knowledge base. Unlike Hermes, not the repo
# name: Claude Code runs inside the clone, so absolute paths in any command contain it.
BASH_MARKERS = tuple(m for m in hermes.TERMINAL_MARKERS if m != 'whats-cookin')
MARKER_TTL = 600  # seconds; a marker older than this no longer suppresses a pull (missed Stop)
QUIET = ('another sync is running',)  # skip reasons not worth a note


def git_dir(repo: Path) -> Path | None:
    """The repo's Git dir, found without running Git (worktrees have a `.git` file)."""
    dot = repo / '.git'
    if dot.is_dir():
        return dot
    try:
        text = dot.read_text().strip()
    except OSError:
        return None
    if not text.startswith('gitdir:'):
        return None
    path = Path(text[len('gitdir:'):].strip())
    return path if path.is_absolute() else (repo / path).resolve()


def touches(vault, event) -> bool:
    """Whether a Claude Code tool call reads or writes mise/ or the kitchen skills. No Git."""
    tool = event.get('tool_name')
    args = event.get('tool_input') or {}
    if not isinstance(args, dict):
        return False
    cwd = event.get('cwd') or str(vault.repo)

    def under(value):
        if not isinstance(value, str) or not value:
            return False
        p = Path(value).expanduser()
        return vault.kb_path(str(p if p.is_absolute() else Path(cwd) / p))

    if tool in ('Read', 'Edit', 'Write', 'MultiEdit'):
        return under(args.get('file_path'))
    if tool in ('Grep', 'Glob'):
        if under(args.get('path') or cwd):  # no path means the cwd, often the repo root
            return True
        pattern = ' '.join(str(args.get(k) or '') for k in ('pattern', 'glob'))
        return tool == 'Glob' and ('mise/' in pattern or any(s in pattern for s in KITCHEN_SKILLS))
    if tool == 'Bash':
        command = args.get('command')
        return isinstance(command, str) and any(m in command for m in BASH_MARKERS)
    if tool == 'Skill':
        name = args.get('skill') or args.get('name')
        return isinstance(name, str) and name.rsplit(':', 1)[-1] in KITCHEN_SKILLS
    return False


def _marker(vault, session_id) -> Path | None:
    gitdir = git_dir(vault.repo)
    if gitdir is None:
        return None
    safe = re.sub(r'[^A-Za-z0-9_.-]', '_', session_id)[:128] or 'session'
    return gitdir / 'claude-mise-autosync' / f'{safe}.pulled'


def _pulled_this_turn(marker, prompt_id) -> bool:
    try:
        data = json.loads(marker.read_text())
        age = time.time() - float(data['at'])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if not 0 <= age < MARKER_TTL:
        return False
    return not prompt_id or data.get('prompt_id') in (None, prompt_id)


def _context(text):
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'additionalContext': text}}


def pull(vault, event):
    """Pull once per turn, before the first tool call that touches the knowledge base.

    Returns a PreToolUse output with a note for Claude, or None. Never raises, never blocks."""
    if not touches(vault, event):
        return None
    marker = _marker(vault, event['session_id'])
    prompt_id = event.get('prompt_id')
    if marker is None or _pulled_this_turn(marker, prompt_id):
        return None
    try:
        marker.parent.mkdir(exist_ok=True)
        marker.write_text(json.dumps({'prompt_id': prompt_id, 'at': time.time()}))
    except OSError:
        pass
    try:
        result = vault.pull()
        if isinstance(result, str):
            return None if result in QUIET else _context(
                f'Mise vault not synced from origin ({result}); it may be stale.')
        if result:
            target = None
            if event.get('tool_name') in ('Edit', 'Write', 'MultiEdit'):
                target = vault.relative(str((event.get('tool_input') or {}).get('file_path', '')))
            return _context(hermes.describe(result, target))
        ahead = vault.git('rev-list', '--count', f'{hermes.TRACKING}..{hermes.MAIN}').strip()
        if ahead not in (b'', b'0'):
            return _context(f'Mise vault: local main is {ahead.decode()} commit(s) ahead of '
                            'origin/main (not pushed yet); the other agent may not see them.')
        return None
    except Exception as exc:  # noqa: BLE001 -- the tool call must go ahead regardless
        cmd = getattr(exc, 'cmd', None)
        step = cmd[4] if isinstance(cmd, list) and len(cmd) > 4 else None
        detail = (f'git {step} failed' if step else
                  str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
        return _context(f'Mise vault not synced from origin ({detail}); it may be stale.')


# --------------------------------------------------------------------------
# hook handlers (each returns the JSON object to print, or None)
# --------------------------------------------------------------------------

def _script_args(event):
    tool_input = event.get('tool_input') or {}
    return {'command': tool_input.get('command', ''), 'workdir': event.get('cwd'),
            'background': tool_input.get('run_in_background')}


def pre(vault, event):
    out = pull(vault, event)  # first, so a writer script's snapshot sees the pulled tree
    if event.get('tool_name') != 'Bash' or not event.get('tool_use_id'):
        return out
    scope = vault.script_scope(_script_args(event))
    if scope:
        snapshot = vault.snapshot(scope)
        with Record(vault, event['session_id']) as rec:
            rec.pending[event['tool_use_id']] = (scope, snapshot)
    return out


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
    marker = _marker(vault, event['session_id'])
    if marker is not None:
        marker.unlink(missing_ok=True)  # the next turn pulls again on first touch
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
