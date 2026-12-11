"""First-touch pull in the Hermes mise-edit-hook plugin: a temp bare remote plus two clones."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / 'integrations/hermes/mise-edit-hook/__init__.py'
spec = importlib.util.spec_from_file_location('mise_hook_pull', PLUGIN)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


class Hooks(dict):
    def register_hook(self, name, fn):
        self[name] = fn


class PullTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()  # macOS: /var -> /private/var
        self.root = root
        self.remote = root / 'remote.git'
        self.repo = root / 'work'
        other = root / 'other'
        subprocess.run(['git', 'init', '-q', '--bare', '--initial-branch=main', self.remote], check=True)
        subprocess.run(['git', 'clone', '-q', self.remote, self.repo], check=True, capture_output=True)
        self.vault = hook.Vault(self.repo, str(self.remote))
        self.put(self.repo, 'mise/wiki/index.md', 'index')
        self.put(self.repo, 'mise/wiki/recipes/dal.md', 'dal v1')
        self.put(self.repo, 'skills/kitchen-wiki/SKILL.md', 'skill')
        self.vault.git('add', '.')
        self.vault.git('commit', '-m', 'fixture')
        self.vault.git('push', '-q', '-u', 'origin', 'main')
        subprocess.run(['git', 'clone', '-q', self.remote, other], check=True, capture_output=True)
        self.other = hook.Vault(other, str(self.remote))
        self.calls = []
        real_git = self.vault.git

        def recording_git(*args, **kwargs):
            self.calls.append(args[0])
            return real_git(*args, **kwargs)

        self.vault.git = recording_git
        self.hooks = Hooks()
        hook.bind(self.hooks, self.vault)
        self.turn = 0

    def put(self, repo, path, content):
        p = repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)

    def push_upstream(self, path='mise/wiki/recipes/dal.md', content='dal v2'):
        self.put(self.other.repo, path, content)
        self.other.git('commit', '-qam', 'upstream edit')
        self.other.git('push', '-q', 'origin', 'main')
        return self.other.rev('HEAD')

    def touch(self, tool='read_file', args=None, call='c1', turn=None):
        args = {'path': str(self.repo / 'mise/wiki/index.md')} if args is None else args
        turn = turn or f't{self.turn}'
        self.hooks['on_tool_start'](tool, args, session_id='s', turn_id=turn, tool_call_id=call)
        return turn

    def new_turn(self, expire_throttle=True):
        self.hooks['on_session_end'](session_id='s', turn_id=f't{self.turn}', completed=True)
        self.turn += 1
        if expire_throttle:
            (self.repo / '.git/mise-autosync-fetch').unlink(missing_ok=True)
        self.calls.clear()

    def head(self):
        return self.vault.rev('HEAD')

    def test_first_touch_pulls_and_notes_changed_files(self):
        tip = self.push_upstream()
        turn = self.touch()
        self.assertEqual(self.head(), tip)
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'dal v2')
        note = self.hooks['transform_tool_result']('read_file', result='index', session_id='s',
                                                    turn_id=turn, tool_call_id='c1')
        self.assertTrue(note.startswith('index\n\n['))
        self.assertIn('1 file(s) changed in mise/wiki/recipes (mise/wiki/recipes/dal.md)', note)
        self.assertIsNone(self.hooks['transform_tool_result']('read_file', result='index', session_id='s',
                                                              turn_id=turn, tool_call_id='c1'))

    def test_write_to_a_just_changed_file_is_called_out(self):
        self.push_upstream()
        turn = self.touch('write_file', {'path': str(self.repo / 'mise/wiki/recipes/dal.md')})
        note = self.hooks['transform_tool_result']('write_file', result='{}', session_id='s',
                                                    turn_id=turn, tool_call_id='c1')
        self.assertIn('This call wrote mise/wiki/recipes/dal.md', note)

    def test_second_touch_in_same_turn_runs_no_git(self):
        self.touch()
        self.assertIn('fetch', self.calls)
        self.calls.clear()
        tip = self.push_upstream()
        self.touch(call='c2', turn='t0')
        self.assertEqual(self.calls, [])
        self.assertNotEqual(self.head(), tip)
        self.new_turn()
        self.touch(call='c3')
        self.assertEqual(self.head(), tip)

    def test_turn_that_never_touches_the_vault_runs_no_git(self):
        for tool, args in [('terminal', {'command': 'ls ~ && uptime'}),
                           ('read_file', {'path': '/etc/hosts'}),
                           ('search_files', {'pattern': 'TODO', 'path': '.'}),
                           ('skill_view', {'name': 'github-pr'}),
                           ('web_search', {'query': 'mise en place'})]:
            self.touch(tool, args)
        self.hooks['on_session_end'](session_id='s', turn_id='t0', completed=True)
        self.assertEqual(self.calls, [])

    def test_throttle_skips_fetch_within_interval(self):
        self.touch()
        tip = self.push_upstream()
        self.new_turn(expire_throttle=False)
        self.touch()
        self.assertNotIn('fetch', self.calls)
        self.assertNotEqual(self.head(), tip)
        self.new_turn(expire_throttle=False)
        (self.repo / '.git/mise-autosync-fetch').write_text('0')
        self.touch()
        self.assertIn('fetch', self.calls)
        self.assertEqual(self.head(), tip)

    def test_diverged_skips_and_leaves_tree_untouched(self):
        self.put(self.repo, 'mise/wiki/index.md', 'local')
        self.vault.git('commit', '-qam', 'local commit')
        local = self.head()
        self.push_upstream()
        with self.assertLogs(hook.LOG, level='WARNING') as logs:
            self.touch()
        self.assertIn('diverged', logs.output[0])
        self.assertEqual(self.head(), local)
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'dal v1')

    def test_conflicting_local_edit_skips_and_keeps_the_edit(self):
        self.put(self.repo, 'mise/wiki/recipes/dal.md', 'local edit')
        before = self.head()
        self.push_upstream()
        with self.assertLogs(hook.LOG, level='WARNING') as logs:
            self.touch()
        self.assertIn('local edits would be overwritten', logs.output[0])
        self.assertEqual(self.head(), before)
        self.assertEqual((self.repo / 'mise/wiki/recipes/dal.md').read_text(), 'local edit')

    def test_unrelated_local_edit_is_carried_over(self):
        self.put(self.repo, 'mise/wiki/index.md', 'local edit')
        tip = self.push_upstream()
        self.touch()
        self.assertEqual(self.head(), tip)
        self.assertEqual((self.repo / 'mise/wiki/index.md').read_text(), 'local edit')

    def test_ahead_of_origin_is_not_an_error(self):
        self.put(self.repo, 'mise/wiki/index.md', 'local')
        self.vault.git('commit', '-qam', hook.SUBJECT)
        local = self.head()
        with self.assertNoLogs(hook.LOG, level='WARNING'):
            self.touch()
        self.assertEqual(self.head(), local)

    def test_not_on_main_skips(self):
        self.vault.git('switch', '-q', '-c', 'dev')
        self.push_upstream()
        with self.assertLogs(hook.LOG, level='WARNING') as logs:
            self.touch()
        self.assertIn('not on main', logs.output[0])

    def test_fetch_failure_does_not_raise(self):
        shutil.rmtree(self.remote)
        before = self.head()
        with self.assertLogs(hook.LOG, level='WARNING') as logs:
            self.touch()
        self.assertIn('fetch', logs.output[0])
        self.assertEqual(self.head(), before)

    def test_touch_detection(self):
        link = self.root / 'hermes-skills' / 'kitchen-wiki'
        link.parent.mkdir()
        link.symlink_to(self.repo / 'skills' / 'kitchen-wiki')
        v = self.vault
        yes = [('read_file', {'path': str(link / 'SKILL.md')}),
               ('read_file', {'path': 'mise/wiki/index.md'}),
               ('search_files', {'pattern': 'dal', 'path': str(self.repo / 'mise')}),
               ('search_files', {'pattern': 'dal', 'path': str(self.repo)}),
               ('patch', {'patch': '*** Update File: mise/wiki/index.md\n'}),
               ('terminal', {'command': 'python3 ~/.hermes/skills/suggest-recipe/scripts/suggest.py'}),
               ('terminal', {'command': 'grep -r tofu $KITCHEN_VAULT/wiki'}),
               ('terminal', {'command': 'ls', 'workdir': str(self.repo / 'mise' / 'wiki')}),
               ('skill_view', {'name': 'grocery-list'}),
               ('skill_view', {'name': 'kitchen:kitchen-wiki'})]
        no = [('read_file', {'path': str(self.root)}),
              ('read_file', {'path': 'notes/todo.md'}),
              ('terminal', {'command': 'echo mise en place'}),
              ('skill_view', {'name': 'github-pr'}),
              ('memory', {'path': str(self.repo / 'mise')}),
              ('read_file', 'not a dict')]
        for tool, args in yes:
            self.assertTrue(v.touches(tool, args), (tool, args))
        for tool, args in no:
            self.assertFalse(v.touches(tool, args), (tool, args))


if __name__ == '__main__':
    unittest.main()
