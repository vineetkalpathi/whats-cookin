"""Claude Code mise autosync hook (integrations/claude/mise_autosync.py), on a throwaway remote."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'integrations/claude/mise_autosync.py'
spec = importlib.util.spec_from_file_location('claude_mise_autosync', SCRIPT)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

# Fails the commit if any staged mise/ file contains "bad" (stands in for Mise lint).
PRE_COMMIT = '''#!/usr/bin/env python3
import subprocess, sys
names = subprocess.check_output(["git", "diff", "--cached", "--name-only", "-z"]).split(b"\\0")
for name in filter(None, names):
    if name.startswith(b"mise/") and b"bad" in subprocess.check_output(["git", "show", b":" + name]):
        sys.exit("lint: " + name.decode() + " is bad")
'''


class ClaudeAutosyncTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()  # macOS: /var -> /private/var
        self.remote = root / 'remote.git'
        self.repo = root / 'work'
        self.run_git(root, 'init', '-q', '--bare', '--initial-branch=main', str(self.remote))
        self.run_git(root, 'clone', '-q', str(self.remote), str(self.repo))
        self.git('config', 'user.name', 'Test User')
        self.git('config', 'user.email', 'test@example.invalid')
        self.put('mise/wiki.md', 'wiki')
        self.put('mise/other.md', 'other')
        self.put('mise/meals.md', 'meals')
        self.put('script.py', 'script')
        self.put('.githooks/pre-commit', PRE_COMMIT)
        (self.repo / '.githooks/pre-commit').chmod(0o755)
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture')
        self.git('push', '-q', '-u', 'origin', 'main')
        self.git('config', 'core.hooksPath', '.githooks')
        self.initial = self.rev('HEAD')
        env = {k: v for k, v in os.environ.items() if k != 'MISE_AUTOSYNC'}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    # helpers -----------------------------------------------------------------

    @staticmethod
    def run_git(cwd, *args):
        return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True,
                              text=True).stdout

    def git(self, *args):
        return self.run_git(self.repo, *args)

    def rev(self, ref):
        return self.git('rev-parse', ref).strip()

    def remote_tip(self):
        return self.git('ls-remote', str(self.remote), 'refs/heads/main').split('\t')[0]

    def put(self, path, text):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def call(self, mode, **event):
        event.setdefault('session_id', 'session-1')
        event.setdefault('cwd', str(self.repo))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hook.main([mode], stdin=io.StringIO(json.dumps(event)), repo=self.repo,
                             remote=str(self.remote))
        self.assertEqual(code, 0)
        return json.loads(out.getvalue()) if out.getvalue().strip() else None

    def claude_write(self, path, text):
        """Claude's Write tool: change the file, then the PostToolUse hook fires."""
        self.put(path, text)
        self.call('post', tool_name='Write', tool_use_id='w',
                  tool_input={'file_path': str(self.repo / path), 'content': text})

    def last_commit_files(self):
        return set(self.git('diff', '--name-only', 'HEAD^', 'HEAD').split())

    def dirty(self):
        return {line[3:] for line in self.git('status', '--porcelain').splitlines()}

    # tests -------------------------------------------------------------------

    def test_commits_and_pushes_only_recorded_mise_files(self):
        self.claude_write('mise/wiki.md', 'edited by claude')
        self.claude_write('script.py', 'edited by claude, outside mise')
        self.put('mise/other.md', 'edited in obsidian')  # not recorded
        out = self.call('stop', stop_hook_active=False)
        self.assertIn('pushed to origin/main', out['systemMessage'])
        self.assertEqual(self.remote_tip(), self.rev('HEAD'))
        self.assertEqual(self.git('rev-list', '--count', f'{self.initial}..HEAD').strip(), '1')
        self.assertEqual(self.git('log', '-1', '--format=%s').strip(), hook.SUBJECT)
        self.assertEqual(self.last_commit_files(), {'mise/wiki.md'})
        self.assertEqual(self.dirty(), {'mise/other.md', 'script.py'})
        # The record is consumed: the next stop does nothing.
        self.assertIsNone(self.call('stop', stop_hook_active=False))

    def test_file_changed_again_after_claude_write_is_not_committed(self):
        self.claude_write('mise/wiki.md', 'edited by claude')
        self.put('mise/wiki.md', 'then edited in obsidian')
        self.assertIsNone(self.call('stop', stop_hook_active=False))
        self.assertEqual(self.rev('HEAD'), self.initial)
        self.assertEqual(self.dirty(), {'mise/wiki.md'})

    def test_record_lives_in_git_dir_not_working_tree(self):
        self.claude_write('mise/wiki.md', 'edited by claude')
        self.assertTrue((self.repo / '.git/claude-mise-autosync/session-1.json').is_file())
        self.assertEqual(self.dirty(), {'mise/wiki.md'})

    def test_writer_script_run_through_bash(self):
        script = self.repo / 'skills/suggest-recipe/scripts/log_meal.py'
        self.put('skills/suggest-recipe/scripts/log_meal.py', '')
        self.git('add', 'skills')
        self.git('commit', '-qm', 'add script', '--no-verify')
        self.git('push', '-q')
        self.put('mise/other.md', 'unrelated edit, already dirty')
        bash = dict(tool_name='Bash', tool_use_id='b1',
                    tool_input={'command': f'python3 {script} tofu-shawarma'})
        self.call('pre', **bash)
        self.put('mise/meals.md', 'logged')
        self.call('post', tool_response={'stdout': '', 'interrupted': False}, **bash)
        self.call('stop', stop_hook_active=False)
        self.assertEqual(self.remote_tip(), self.rev('HEAD'))
        self.assertEqual(self.last_commit_files(), {'mise/meals.md'})

    def test_other_bash_commands_record_nothing(self):
        bash = dict(tool_name='Bash', tool_use_id='b2',
                    tool_input={'command': f"echo x > {self.repo / 'mise/wiki.md'}"})
        self.call('pre', **bash)
        self.put('mise/wiki.md', 'x')
        self.call('post', tool_response={}, **bash)
        self.assertIsNone(self.call('stop', stop_hook_active=False))
        self.assertEqual(self.rev('HEAD'), self.initial)

    def test_non_autosync_local_commit_blocks_push(self):
        self.put('script.py', 'development')
        self.git('commit', '-qam', 'manual development')
        self.claude_write('mise/wiki.md', 'edited by claude')
        out = self.call('stop', stop_hook_active=False)
        self.assertIn('non-autosync', out['systemMessage'])
        self.assertNotIn('decision', out)
        self.assertEqual(self.remote_tip(), self.initial)
        self.assertEqual(self.dirty(), {'mise/wiki.md'})

    def test_failed_pre_commit_blocks_once_then_retries(self):
        self.claude_write('mise/wiki.md', 'bad page')
        out = self.call('stop', stop_hook_active=False)
        self.assertEqual(out['decision'], 'block')
        self.assertIn('mise/wiki.md is bad', out['reason'])
        self.assertEqual(self.rev('HEAD'), self.initial)
        # Claude stops again without fixing: no second block, just a notice.
        out = self.call('stop', stop_hook_active=True)
        self.assertNotIn('decision', out)
        self.assertIn('pre-commit', out['systemMessage'])
        # Claude fixes the page; the next stop commits and pushes it.
        self.claude_write('mise/wiki.md', 'good page')
        out = self.call('stop', stop_hook_active=False)
        self.assertIn('pushed', out['systemMessage'])
        self.assertEqual(self.remote_tip(), self.rev('HEAD'))
        self.assertEqual(self.last_commit_files(), {'mise/wiki.md'})

    def test_not_on_main_keeps_record_for_later(self):
        self.git('switch', '-q', '-c', 'feature')
        self.claude_write('mise/wiki.md', 'edited by claude')
        out = self.call('stop', stop_hook_active=False)
        self.assertIn('not on main', out['systemMessage'])
        self.git('switch', '-q', 'main')
        self.call('stop', stop_hook_active=False)
        self.assertEqual(self.remote_tip(), self.rev('HEAD'))
        self.assertEqual(self.last_commit_files(), {'mise/wiki.md'})

    def test_push_failure_keeps_commit(self):
        self.claude_write('mise/wiki.md', 'edited by claude')
        other = self.repo.parent / 'other'
        self.run_git(self.repo.parent, 'clone', '-q', str(self.remote), str(other))
        (other / 'mise/other.md').write_text('pushed from elsewhere')
        self.run_git(other, '-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-qam', 'remote')
        self.run_git(other, 'push', '-q')
        out = self.call('stop', stop_hook_active=False)
        self.assertIn("origin/main has commits you don't have", out['systemMessage'])
        self.assertNotEqual(self.rev('HEAD'), self.initial)
        self.assertEqual(self.last_commit_files(), {'mise/wiki.md'})
        self.assertNotEqual(self.remote_tip(), self.rev('HEAD'))

    def test_disabled_by_env(self):
        with mock.patch.dict(os.environ, {'MISE_AUTOSYNC': '0'}):
            self.claude_write('mise/wiki.md', 'edited by claude')
            self.assertIsNone(self.call('stop', stop_hook_active=False))
        self.assertEqual(self.rev('HEAD'), self.initial)

    def test_cli_as_claude_code_runs_it(self):
        # stdin JSON + $CLAUDE_PROJECT_DIR, default pinned remote. The temp clone's origin isn't
        # the pinned GitHub URL, so the sync refuses, with a notice and exit code 0.
        def run(mode, event):
            return subprocess.run(['python3', str(SCRIPT), mode], input=json.dumps(event),
                                  capture_output=True, text=True, timeout=60,
                                  env=dict(os.environ, CLAUDE_PROJECT_DIR=str(self.repo)))
        self.put('mise/wiki.md', 'edited by claude')
        r = run('post', {'session_id': 's', 'tool_name': 'Write',
                         'tool_input': {'file_path': str(self.repo / 'mise/wiki.md')}})
        self.assertEqual((r.returncode, r.stdout), (0, ''), r.stderr)
        r = run('stop', {'session_id': 's', 'stop_hook_active': False})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('origin does not match', json.loads(r.stdout)['systemMessage'])
        self.assertEqual(self.rev('HEAD'), self.initial)


if __name__ == '__main__':
    unittest.main()
