"""Event-driven auto-commit for the canonical Mise checkout, never for its scripts."""
import fcntl
import hashlib
import json
import logging
import os
from pathlib import Path
import shlex
import subprocess
from threading import Lock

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


class Vault:
    # Overridable by other harnesses (integrations/claude/mise_autosync.py subclasses this).
    subject = SUBJECT                      # subject for new autosync commits
    subjects = (SUBJECT,)                  # subjects allowed in unpushed local commits
    identity = ('vineet (mise autosync)', '42815017+vineetkalpathi@users.noreply.github.com')

    def __init__(self, repo, remote=REMOTE):
        self.repo = Path(repo).resolve()
        self.remote = remote

    def git(self, *args, data=None):
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0',
                   GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=8')
        for name in ('AUTHOR', 'COMMITTER'):
            if self.identity:
                env[f'GIT_{name}_NAME'], env[f'GIT_{name}_EMAIL'] = self.identity
        return subprocess.run(['git', '-C', str(self.repo), '--literal-pathspecs', *args],
                              input=data, capture_output=True, check=True, timeout=25, env=env).stdout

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
            for marker in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge',
                           'rebase-apply', 'sequencer', 'BISECT_START', 'index.lock'):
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


def bind(ctx, vault):
    guard = Lock()
    before = {}
    pending = {}

    def start(tool_name, args, session_id=None, turn_id=None, tool_call_id=None, **_kw):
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
            for key in [k for k in before if k[:2] == (session_id, turn_id)]:
                before.pop(key)
        if completed and not failed and not interrupted and writes:
            try:
                vault.sync(writes)
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                # Don't log tool output, content, or command arguments. Keep local changes intact.
                detail = exc.cmd[4] if isinstance(exc, subprocess.CalledProcessError) else type(exc).__name__
                LOG.warning('Mise autosync did not finish (%s); inspect local Git status', detail)

    ctx.register_hook('on_tool_start', start)
    ctx.register_hook('post_tool_call', post)
    ctx.register_hook('on_session_end', finish)


def register(ctx):
    canonical = (Path.home() / 'whats-cookin' / 'mise').resolve()
    configured = Path(os.environ.get('KITCHEN_VAULT', str(canonical))).expanduser().resolve()
    if configured == canonical and configured.is_dir():
        bind(ctx, Vault(configured.parent))
