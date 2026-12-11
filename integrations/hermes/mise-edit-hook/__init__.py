"""Event-driven sync for the canonical Mise checkout, never for its scripts.

Pull: fast-forward local main from the pinned remote before the first tool call of a turn
that touches mise/ or the kitchen skills. Push: commit confirmed Mise edits at turn end.
"""
import fcntl
import hashlib
import json
import logging
import os
from pathlib import Path
import shlex
import subprocess
from threading import Event, Lock
import time

LOG = logging.getLogger(__name__)
REMOTE = 'git@github.com:vineetkalpathi/whats-cookin.git'
MAIN = 'refs/heads/main'
TRACKING = 'refs/remotes/origin/main'
SUBJECT = 'chore(mise): autosync vault'
WRITERS = {
    'skills/kitchen-wiki/scripts/capture.py': 'mise/raw/',
    'skills/suggest-recipe/scripts/log_meal.py': 'mise/meals.md',
    'skills/grocery-list/scripts/grocery_list.py': 'mise/lists/',
}
MARKERS = ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge',
           'rebase-apply', 'sequencer', 'BISECT_START', 'index.lock')
KITCHEN_SKILLS = ('kitchen-wiki', 'suggest-recipe', 'grocery-list')
FILE_TOOLS = ('read_file', 'write_file', 'patch', 'search_files')
# Terminal commands that mention any of these are treated as touching the knowledge base.
TERMINAL_MARKERS = ('mise/', 'KITCHEN_VAULT', 'whats-cookin', *KITCHEN_SKILLS,
                    *(Path(w).name for w in WRITERS), 'kitchen_vault.py')
FETCH_INTERVAL = 60  # seconds between fetches, across sessions
FETCH_TIMEOUT = 10   # keep well under Hermes's 30s hook budget


class Vault:
    # Overridable by other harnesses (integrations/claude/mise_autosync.py subclasses this).
    subject = SUBJECT                      # subject for new autosync commits
    subjects = (SUBJECT,)                  # subjects allowed in unpushed local commits
    identity = ('vineet (mise autosync)', '42815017+vineetkalpathi@users.noreply.github.com')

    def __init__(self, repo, remote=REMOTE):
        self.repo = Path(repo).resolve()
        self.remote = remote

    def git(self, *args, data=None, timeout=25):
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0',
                   GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=8')
        for name in ('AUTHOR', 'COMMITTER'):
            if self.identity:
                env[f'GIT_{name}_NAME'], env[f'GIT_{name}_EMAIL'] = self.identity
        return subprocess.run(['git', '-C', str(self.repo), '--literal-pathspecs', *args],
                              input=data, capture_output=True, check=True, timeout=timeout, env=env).stdout

    def relative(self, value):
        p = Path(value)
        if not p.is_absolute() or p.resolve() != p:
            return None
        try:
            path = p.relative_to(self.repo)
        except ValueError:
            return None
        return str(path) if len(path.parts) > 1 and path.parts[0] == 'mise' else None

    def fingerprint(self, path):
        p = self.repo / path
        if self.relative(p) != path:
            return None
        try:
            if not p.is_file():
                return ('missing',) if not p.exists() else None
            with p.open('rb') as f:
                return ('file', hashlib.file_digest(f, 'sha256').hexdigest(), p.stat().st_mode)
        except FileNotFoundError:
            return ('missing',)

    def dirty(self, scope='mise/'):
        rows = self.git('status', '--porcelain=v1', '-z', '--no-renames',
                        '--untracked-files=all', '--', scope).split(b'\0')[:-1]
        return {os.fsdecode(row[3:]): row[:2] for row in rows}

    def snapshot(self, scope):
        return {p: self.fingerprint(p) for p in self.dirty(scope)}

    def script_scope(self, args):
        if not isinstance(args, dict) or args.get('background'):
            return None
        try:
            words = shlex.split(args.get('command', ''))
        except (ValueError, TypeError):
            return None
        if len(words) < 2 or Path(words[0]).name not in ('python', 'python3'):
            return None
        script = Path(words[1]).expanduser()
        if not script.is_absolute():
            cwd = args.get('workdir')
            if not cwd or not Path(cwd).is_absolute():
                return None
            script = Path(cwd) / script
        # Resolve installed skill symlinks. Deliberately don't guess at shell pipelines.
        if any(c in args['command'] for c in ('|', ';', '&&', '>', '<', '\n', '`', '$', '\\')):
            return None
        try:
            relative = str(script.resolve().relative_to(self.repo))
        except ValueError:
            return None
        return WRITERS.get(relative)

    def check_outgoing(self, base, tip):
        rows = self.git('rev-list', '--parents', f'{base}..{tip}').decode().splitlines()
        for row in rows:
            sha, *parents = row.split()
            if len(parents) != 1 or self.git('show', '-s', '--format=%s', sha).strip().decode() not in self.subjects:
                raise RuntimeError('local branch contains a non-autosync commit')
            paths = self.git('diff-tree', '--no-commit-id', '--name-only', '--no-renames',
                             '-r', '-z', parents[0], sha).split(b'\0')[:-1]
            if not paths or any(not p.startswith(b'mise/') for p in paths):
                raise RuntimeError('local branch contains changes outside mise/')
        return bool(rows)

    def rev(self, ref):
        return self.git('rev-parse', '--verify', ref).strip().decode('ascii')

    def sync(self, writes):
        """Commit and push observed writes. Returns a skip reason, or None if it ran to the end."""
        if not writes:
            return 'nothing to sync'
        if self.git('symbolic-ref', 'HEAD').strip() != MAIN.encode():
            return 'not on main'
        if self.git('remote', 'get-url', '--push', '--all', 'origin').splitlines() != [os.fsencode(self.remote)]:
            raise RuntimeError('origin does not match the configured push destination')
        gitdir = Path(os.fsdecode(self.git('rev-parse', '--absolute-git-dir').rstrip(b'\n')))
        with (gitdir / 'mise-autosync.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for marker in MARKERS:
                if (gitdir / marker).exists():
                    return 'a Git operation is in progress'
            if self.git('ls-files', '--unmerged', '-z'):
                return 'unmerged files'
            base, tip = self.rev(TRACKING), self.rev(MAIN)
            self.check_outgoing(base, tip)
            dirty = self.dirty()
            selected = sorted(p for p, stamp in writes.items() if p in dirty and stamp is not None
                              and dirty[p][:1] in (b' ', b'?') and self.fingerprint(p) == stamp)
            new = [p for p in selected if dirty[p] == b'??']
            if selected:
                if self.git('symbolic-ref', 'HEAD').strip() != MAIN.encode() or self.rev(MAIN) != tip:
                    return 'main moved during sync'
                if new:
                    self.git('add', '--intent-to-add', '--pathspec-from-file=-', '--pathspec-file-nul',
                             data=b''.join(os.fsencode(p) + b'\0' for p in new))
                self.git('commit', '--only', '-m', self.subject, '--pathspec-from-file=-', '--pathspec-file-nul',
                         data=b''.join(os.fsencode(p) + b'\0' for p in selected))
                tip = self.rev(MAIN)
                LOG.info('Mise autosync committed %s (%d files)', tip[:12], len(selected))
            if not self.check_outgoing(base, tip):
                return 'nothing to commit or push'
            live = self.git('ls-remote', '--exit-code', self.remote, MAIN).split(b'\t', 1)[0].decode('ascii')
            self.git('merge-base', '--is-ancestor', live, tip)
            if self.check_outgoing(live, tip):
                self.git('push', '--no-follow-tags', '--recurse-submodules=no', self.remote, f'{tip}:{MAIN}')
                LOG.info('Mise autosync pushed %s to origin/main', tip[:12])
            self.git('update-ref', TRACKING, tip, base)

    # ---- pull on first touch -------------------------------------------------------------

    def kb_path(self, value):
        """Whether a tool path points into mise/ or the kitchen skills. No git, no I/O beyond resolve()."""
        if not isinstance(value, str) or not value:
            return False
        p = Path(value).expanduser()
        if not p.is_absolute():
            # Relative to a task cwd the plugin can't see: go by the path's own components.
            return 'mise' in p.parts or any(s in p.parts for s in KITCHEN_SKILLS)
        try:
            rel = p.resolve().relative_to(self.repo)  # resolve() follows ~/.hermes/skills links
        except (ValueError, OSError, RuntimeError):
            return False
        return not rel.parts or rel.parts[0] in ('mise', 'skills')

    def touches(self, tool_name, args):
        """Whether a tool call reads or writes the knowledge base."""
        if not isinstance(args, dict):
            return False
        if tool_name == 'skill_view':
            name = args.get('name')
            return isinstance(name, str) and name.rsplit(':', 1)[-1] in KITCHEN_SKILLS
        if tool_name == 'terminal':
            command = args.get('command')
            if isinstance(command, str) and any(m in command for m in TERMINAL_MARKERS):
                return True
            return self.kb_path(args.get('workdir'))
        if tool_name in FILE_TOOLS:
            if self.kb_path(args.get('path')):
                return True
            body = args.get('patch')  # V4A-style patches name their files in the body
            return isinstance(body, str) and ('mise/' in body or any(s in body for s in KITCHEN_SKILLS))
        return False

    def is_ancestor(self, older, newer):
        try:
            self.git('merge-base', '--is-ancestor', older, newer)
            return True
        except subprocess.CalledProcessError as exc:
            if exc.returncode == 1:
                return False
            raise

    def pull(self):
        """Fast-forward local main to the pinned remote, before reading or editing the vault.

        Returns the list of mise/ paths that changed (empty if already current, or ahead with
        commits sync() will push), or a skip-reason string, like sync(). Raises only on
        unexpected Git or OS errors. Never stashes, merges, rebases or forces: `merge --ff-only`
        refuses, leaving the tree untouched, if a local edit would be overwritten.
        Harness-neutral: callers decide when to call it (Hermes: first vault touch per turn).
        """
        if self.git('symbolic-ref', 'HEAD').strip() != MAIN.encode():
            return 'not on main'
        if self.git('remote', 'get-url', '--push', '--all', 'origin').splitlines() != [os.fsencode(self.remote)]:
            raise RuntimeError('origin does not match the configured push destination')
        gitdir = Path(os.fsdecode(self.git('rev-parse', '--absolute-git-dir').rstrip(b'\n')))
        with (gitdir / 'mise-autosync.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # same lock as sync()
            except BlockingIOError:
                return 'another sync is running'
            for marker in MARKERS:
                if (gitdir / marker).exists():
                    return 'a Git operation is in progress'
            if self.git('ls-files', '--unmerged', '-z'):
                return 'unmerged files'
            stamp = gitdir / 'mise-autosync-fetch'
            try:
                last = float(stamp.read_text())
            except (OSError, ValueError):
                last = 0.0
            now = time.time()
            if not 0 <= now - last < FETCH_INTERVAL:
                stamp.write_text(repr(now))  # stamp attempts too, so an outage isn't retried every call
                # No '+': a rewritten remote main fails the fetch instead of moving TRACKING backwards.
                self.git('fetch', '--quiet', '--no-tags', '--no-recurse-submodules', self.remote,
                         f'{MAIN}:{TRACKING}', timeout=FETCH_TIMEOUT)
            local, remote = self.rev(MAIN), self.rev(TRACKING)
            if local == remote or self.is_ancestor(remote, local):
                return []
            if not self.is_ancestor(local, remote):
                return 'local main and origin/main have diverged'
            try:
                self.git('merge', '--ff-only', '--quiet', remote)
            except subprocess.CalledProcessError:
                return 'fast-forward refused; local edits would be overwritten'
            changed = self.git('diff', '--name-only', '-z', '--no-renames', local, remote,
                               '--', 'mise/').split(b'\0')[:-1]
            return [os.fsdecode(p) for p in changed]

def describe(changed, target=None):
    """One-line note for the model listing the vault files a pull changed."""
    dirs = sorted({str(Path(p).parent) for p in changed})
    where = dirs[0] if len(dirs) == 1 else f'{len(dirs)} folders'
    shown = ', '.join(changed[:10]) + (f', and {len(changed) - 10} more' if len(changed) > 10 else '')
    note = (f'Mise vault updated from origin before this tool call: {len(changed)} file(s) changed '
            f'in {where} ({shown}). Re-read any of these you read earlier in this conversation.')
    if target in changed:
        note += (f' This call wrote {target}, which had just changed: re-read it and check '
                 'that the upstream changes were kept.')
    return note


def bind(ctx, vault):
    guard = Lock()
    before = {}
    pending = {}
    checked = {}  # (session_id, turn_id) -> Event, set once this turn's pull attempt is done
    notes = {}    # (session_id, turn_id, tool_call_id) -> note appended to that tool's result

    def maybe_pull(tool_name, args, session_id, turn_id, tool_call_id):
        # At most one pull per turn, before the first tool call that touches the knowledge base.
        # Turns that never touch it run no git. Fail-open: any problem is logged, never raised.
        if not session_id or not turn_id:
            return
        key = session_id, turn_id
        with guard:
            done = checked.get(key)
        if done is not None:
            done.wait(FETCH_TIMEOUT + 5)  # a parallel tool call may still be pulling
            return
        if not vault.touches(tool_name, args):
            return
        with guard:
            if key in checked:
                done, mine = checked[key], False
            else:
                done = checked[key] = Event()
                mine = True
        if not mine:
            done.wait(FETCH_TIMEOUT + 5)
            return
        try:
            changed = vault.pull()
            if isinstance(changed, str):
                LOG.warning('Mise pull skipped (%s); the vault may be stale', changed)
            elif changed:
                target = vault.relative(str(Path(args.get('path', '')).expanduser())) \
                    if tool_name in ('write_file', 'patch') and isinstance(args.get('path'), str) else None
                note = describe(changed, target)
                LOG.info('Mise pull fast-forwarded %d vault file(s)', len(changed))
                if tool_call_id:
                    with guard:
                        notes[session_id, turn_id, tool_call_id] = note
        except Exception as exc:  # noqa: BLE001 -- the tool call must go ahead regardless
            cmd = getattr(exc, 'cmd', None)
            detail = cmd[4] if isinstance(cmd, list) and len(cmd) > 4 else (
                str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__)
            LOG.warning('Mise pull skipped (%s); the vault may be stale', detail)
        finally:
            done.set()

    def start(tool_name, args, session_id=None, turn_id=None, tool_call_id=None, **_kw):
        maybe_pull(tool_name, args, session_id, turn_id, tool_call_id)
        if tool_name != 'terminal' or not all((session_id, turn_id, tool_call_id)):
            return
        scope = vault.script_scope(args)
        if scope:
            snapshot = vault.snapshot(scope)
            with guard:
                before[session_id, turn_id, tool_call_id] = scope, snapshot

    def post(tool_name, result, session_id=None, turn_id=None, tool_call_id=None, status=None, **_kw):
        if not session_id or not turn_id or tool_name not in ('write_file', 'patch', 'terminal'):
            return
        with guard:
            script = before.pop((session_id, turn_id, tool_call_id), None)
        if status not in ('ok', 'success'):
            return
        try:
            body = json.loads(result) if isinstance(result, str) else result
        except ValueError:
            return
        if not isinstance(body, dict) or body.get('error') or body.get('success') is False:
            return
        if tool_name == 'terminal':
            if not script or body.get('exit_code') != 0:
                return
            scope, prior = script
            writes = {p: stamp for p, stamp in vault.snapshot(scope).items() if prior.get(p) != stamp}
        else:
            paths = body.get('files_modified', [])
            if not isinstance(paths, list):
                return
            selected = (vault.relative(p) for p in paths if isinstance(p, str))
            writes = {p: vault.fingerprint(p) for p in selected if p}
        if writes:
            with guard:
                pending.setdefault((session_id, turn_id), {}).update(writes)

    def finish(session_id=None, turn_id=None, completed=False, failed=False, interrupted=False, **_kw):
        if not session_id or not turn_id:
            return
        with guard:
            writes = pending.pop((session_id, turn_id), {})
            checked.pop((session_id, turn_id), None)
            for table in (before, notes):
                for key in [k for k in table if k[:2] == (session_id, turn_id)]:
                    table.pop(key)
        if completed and not failed and not interrupted and writes:
            try:
                vault.sync(writes)
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                # Don't log tool output, content, or command arguments. Keep local changes intact.
                detail = exc.cmd[4] if isinstance(exc, subprocess.CalledProcessError) else type(exc).__name__
                LOG.warning('Mise autosync did not finish (%s); inspect local Git status', detail)

    def transform(tool_name=None, result=None, session_id=None, turn_id=None, tool_call_id=None, **_kw):
        with guard:
            note = notes.pop((session_id, turn_id, tool_call_id), None)
        if note and isinstance(result, str):
            return f'{result}\n\n[{note}]'
        return None

    ctx.register_hook('on_tool_start', start)
    ctx.register_hook('post_tool_call', post)
    ctx.register_hook('transform_tool_result', transform)
    ctx.register_hook('on_session_end', finish)


def register(ctx):
    canonical = (Path.home() / 'whats-cookin' / 'mise').resolve()
    configured = Path(os.environ.get('KITCHEN_VAULT', str(canonical))).expanduser().resolve()
    if configured == canonical and configured.is_dir():
        bind(ctx, Vault(configured.parent))
