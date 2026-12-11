"""First-touch pull in the Claude Code hook (integrations/claude/mise_autosync.py `pre`).

A temp bare remote plus two clones: `work` is where Claude runs, `other` stands in for the
other agent pushing vault edits.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / 'integrations/claude/mise_autosync.py'
spec = importlib.util.spec_from_file_location('claude_mise_pull', SCRIPT)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


class ClaudePullTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()  # macOS: /var -> /private/var
        self.remote = root / 'remote.git'
        self.repo = root / 'work'
        self.other = root / 'other'
        self.run_git(root, 'init', '-q', '--bare', '--initial-branch=main', str(self.remote))
        self.run_git(root, 'clone', '-q', str(self.remote), str(self.repo))
        self.git('config', 'user.name', 'Test User')
        self.git('config', 'user.email', 'test@example.invalid')
        self.put(self.repo, 'mise/wiki/index.md', 'index')
        self.put(self.repo, 'mise/wiki/recipes/dal.md', 'dal v1')
        self.put(self.repo, 'skills/kitchen-wiki/SKILL.md', 'skill')
        self.put(self.repo, 'src/app.py', 'code')
        self.git('add', '.')
        self.git('commit', '-qm', 'fixture')
        self.git('push', '-q', '-u', 'origin', 'main')
        self.run_git(root, 'clone', '-q', str(self.remote), str(self.other))
        self.run_git(self.other, 'config', 'user.name', 'Other')
        self.run_git(self.other, 'config', 'user.email', 'other@example.invalid')
        self.initial = self.rev('HEAD')
        env = {k: v for k, v in os.environ.items() if k != 'MISE_AUTOSYNC'}
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        # Count the hook's own Git calls (Vault.git), to prove non-vault calls run none.
        self.calls = []
        real = hook.ClaudeVault.git

        def counting(vault, *args, **kwargs):
            self.calls.append(args[0])
            return real(vault, *args, **kwargs)

        patcher = mock.patch.object(hook.ClaudeVault, 'git', counting)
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

    @staticmethod
    def put(repo, path, text):
        p = repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def push_upstream(self, path='mise/wiki/recipes/dal.md', text='dal v2'):
        self.put(self.other, path, text)
        self.run_git(self.other, 'add', '.')
        self.run_git(self.other, 'commit', '-qm', 'upstream edit')
        self.run_git(self.other, 'push', '-q', 'origin', 'main')

    def expire_throttle(self):
        (self.repo / '.git' / 'mise-autosync-fetch').unlink(missing_ok=True)

    def call(self, mode, **event):
        event.setdefault('session_id', 'session-1')
        event.setdefault('cwd', str(self.repo))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hook.main([mode], stdin=io.StringIO(json.dumps(event)), repo=self.repo,
                             remote=str(self.remote))
        self.assertEqual(code, 0)
        return json.loads(out.getvalue()) if out.getvalue().strip() else None

    def pre(self, tool_name, tool_input, **event):
        event.setdefault('prompt_id', 'prompt-1')
        return self.call('pre', tool_name=tool_name, tool_input=tool_input,
                         tool_use_id='t', **event)

    def read(self, path, **event):
        return self.pre('Read', {'file_path': str(self.repo / path)}, **event)

    @staticmethod
    def context(out):
        return out['hookSpecificOutput']['additionalContext'] if out else None

    # tests -------------------------------------------------------------------

    def test_first_touch_pulls_and_reports_changed_files(self):
        self.push_upstream()
        out = self.read('mise/wiki/recipes/dal.md')
        self.assertEqual(out['hookSpecificOutput']['hookEventName'], 'PreToolUse')
        self.assertNotIn('permissionDecision', out['hookSpecificOutput'])  # never decides
        self.assertIn('mise/wiki/recipes/dal.md', self.context(out))
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'dal v2')

    def test_second_touch_same_turn_runs_no_git(self):
        self.read('mise/wiki/index.md')
        self.calls.clear()
        self.push_upstream()
        self.assertIsNone(self.read('mise/wiki/recipes/dal.md'))
        self.assertEqual(self.calls, [])
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'dal v1')

    def test_non_vault_calls_run_no_git(self):
        self.push_upstream()
        self.assertIsNone(self.read('src/app.py'))
        self.assertIsNone(self.pre('Bash', {'command': 'python3 -m unittest'}))
        self.assertIsNone(self.pre('Grep', {'pattern': 'x', 'path': str(self.repo / 'src')}))
        self.assertIsNone(self.pre('Skill', {'skill': 'plugin-authoring'}))
        self.assertIsNone(self.pre('WebFetch', {'url': 'https://example.com/mise/'}))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.rev('HEAD'), self.initial)

    def test_relative_paths_resolve_against_cwd(self):
        self.push_upstream()
        self.assertIsNone(self.pre('Grep', {'pattern': 'x', 'path': '.'},
                                   cwd=str(self.repo / 'src')))
        self.assertEqual(self.calls, [])
        out = self.pre('Grep', {'pattern': 'dal', 'path': 'recipes'},
                       cwd=str(self.repo / 'mise/wiki'))
        self.assertIn('dal.md', self.context(out))

    def test_skill_trigger(self):
        self.push_upstream()
        out = self.pre('Skill', {'skill': 'suggest-recipe'})
        self.assertIn('dal.md', self.context(out))

    def test_bash_trigger(self):
        self.push_upstream()
        out = self.pre('Bash', {'command': 'grep -ril tofu mise/wiki'})
        self.assertIn('dal.md', self.context(out))

    def test_stop_clears_marker_and_next_turn_pulls_again(self):
        self.read('mise/wiki/index.md')
        self.call('stop', stop_hook_active=False)
        self.push_upstream()
        self.expire_throttle()
        out = self.read('mise/wiki/index.md', prompt_id='prompt-2')
        self.assertIn('dal.md', self.context(out))

    def test_new_prompt_id_or_stale_marker_pulls_again(self):
        self.read('mise/wiki/index.md')  # no Stop (e.g. interrupted turn)
        self.push_upstream()
        self.expire_throttle()
        self.assertIn('dal.md', self.context(self.read('mise/wiki/index.md', prompt_id='p2')))
        # Without a prompt_id, only the marker's age frees it.
        self.push_upstream(text='dal v3')
        self.expire_throttle()
        self.read('mise/wiki/index.md', prompt_id=None)
        self.push_upstream(text='dal v4')
        self.expire_throttle()
        self.assertIsNone(self.read('mise/wiki/index.md', prompt_id=None))
        with mock.patch.object(hook.time, 'time', return_value=time.time() + hook.MARKER_TTL + 1):
            self.assertIn('dal.md', self.context(self.read('mise/wiki/index.md', prompt_id=None)))

    def test_diverged_skips_and_leaves_tree(self):
        self.push_upstream()
        self.put(self.repo, 'mise/wiki/index.md', 'local')
        self.git('commit', '-qam', 'local commit')
        tip = self.rev('HEAD')
        out = self.read('mise/wiki/index.md')
        self.assertIn('diverged', self.context(out))
        self.assertEqual(self.rev('HEAD'), tip)
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'dal v1')

    def test_would_overwrite_skips_and_keeps_local_edit(self):
        self.push_upstream()
        self.put(self.repo, 'mise/wiki/recipes/dal.md', 'my uncommitted edit')
        out = self.read('mise/wiki/recipes/dal.md')
        self.assertIn('overwritten', self.context(out))
        self.assertEqual(self.rev('HEAD'), self.initial)
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'my uncommitted edit')

    def test_local_ahead_gives_notice(self):
        self.put(self.repo, 'mise/wiki/index.md', 'local')
        self.git('commit', '-qam', 'unpushed')
        self.assertIn('ahead', self.context(self.read('mise/wiki/index.md')))

    def test_fetch_failure_still_allows_tool(self):
        # Point origin and the pinned remote at a missing repo: the fetch fails.
        missing = str(self.remote.parent / 'missing.git')
        self.git('remote', 'set-url', 'origin', missing)
        self.expire_throttle()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hook.main(['pre'], stdin=io.StringIO(json.dumps({
                'session_id': 's2', 'prompt_id': 'p', 'cwd': str(self.repo), 'tool_name': 'Read',
                'tool_input': {'file_path': str(self.repo / 'mise/wiki/index.md')}})),
                repo=self.repo, remote=missing)
        self.assertEqual(code, 0)
        result = json.loads(out.getvalue())['hookSpecificOutput']
        self.assertNotIn('permissionDecision', result)
        self.assertIn('git fetch failed', result['additionalContext'])

    def test_disabled_by_env(self):
        self.push_upstream()
        with mock.patch.dict(os.environ, {'MISE_AUTOSYNC': '0'}):
            self.assertIsNone(self.read('mise/wiki/index.md'))
        self.assertEqual(self.calls, [])

    def test_writer_snapshot_still_recorded_after_pull(self):
        script = self.repo / 'skills/suggest-recipe/scripts/log_meal.py'
        self.put(self.repo, 'skills/suggest-recipe/scripts/log_meal.py', '')
        self.git('add', '.')
        self.git('commit', '-qm', 'script')
        self.git('push', '-q')
        command = f'python3 {script} dal'
        self.pre('Bash', {'command': command})
        self.put(self.repo, 'mise/meals.md', 'logged')
        self.call('post', tool_name='Bash', tool_use_id='t', tool_input={'command': command},
                  tool_response={'stdout': ''})
        record = json.loads((self.repo / '.git/claude-mise-autosync/session-1.json').read_text())
        self.assertIn('mise/meals.md', record['writes'])

    def test_cli_as_claude_code_runs_it(self):
        # stdin JSON + $CLAUDE_PROJECT_DIR, default pinned remote. The temp clone's origin isn't
        # the pinned GitHub URL, so the pull refuses: exit 0, a note, the tool is allowed.
        event = {'session_id': 's', 'prompt_id': 'p', 'cwd': str(self.repo),
                 'hook_event_name': 'PreToolUse', 'tool_name': 'Read', 'tool_use_id': 't',
                 'tool_input': {'file_path': str(self.repo / 'mise/wiki/index.md')}}
        r = subprocess.run([sys.executable, str(SCRIPT), 'pre'], input=json.dumps(event),
                           capture_output=True, text=True, timeout=60,
                           env=dict(os.environ, CLAUDE_PROJECT_DIR=str(self.repo)))
        self.assertEqual(r.returncode, 0, r.stderr)
        result = json.loads(r.stdout)['hookSpecificOutput']
        self.assertNotIn('permissionDecision', result)
        self.assertIn('origin does not match', result['additionalContext'])


if __name__ == '__main__':
    unittest.main()
