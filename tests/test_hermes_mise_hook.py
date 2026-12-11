import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / 'integrations/hermes/mise-edit-hook/__init__.py'
spec = importlib.util.spec_from_file_location('mise_hook', PLUGIN)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


class Hooks(dict):
    def register_hook(self, name, fn):
        self[name] = fn


class MiseHookTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()  # macOS: /var -> /private/var; the hook rejects symlinked paths
        self.remote = root / 'remote.git'
        self.repo = root / 'work'
        subprocess.run(['git', 'init', '-q', '--bare', '--initial-branch=main', self.remote], check=True)
        subprocess.run(['git', 'clone', '-q', self.remote, self.repo], check=True, capture_output=True)
        self.vault = hook.Vault(self.repo, str(self.remote))
        self.git = self.vault.git
        (self.repo / 'mise').mkdir()
        self.put('mise/wiki.md', 'wiki')
        self.put('mise/meals.md', 'meals')
        self.put('mise/remove.md', 'obsolete')
        self.put('script.py', 'script')
        self.put('.gitignore', 'mise/Clippings/\n')
        self.git('add', '.')
        self.git('commit', '-m', 'fixture')
        self.git('push', '-u', 'origin', 'main')
        self.initial = self.vault.rev('HEAD')
        self.hooks = Hooks()
        hook.bind(self.hooks, self.vault)
        self.key = dict(session_id='session', turn_id='turn')

    def put(self, path, content):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)

    def remote_tip(self):
        return self.git('ls-remote', str(self.remote), hook.MAIN).split(b'\t')[0].decode()

    def post(self, *paths, status='ok', tool='patch'):
        self.hooks['post_tool_call'](tool, {'files_modified': [str(self.repo / p) for p in paths]},
                                     status=status, **self.key)

    def finish(self, **kwargs):
        self.hooks['on_session_end'](**self.key, **kwargs)

    def test_batch_only_observed_paths(self):
        for path in ('mise/wiki.md', 'mise/[new].md', 'mise/Clippings/ignored.md', 'script.py', 'mise/meals.md'):
            self.put(path, 'edit')
        self.git('add', 'script.py')
        (self.repo / 'mise/remove.md').unlink()
        self.post('script.py', 'mise/wiki.md', 'mise/Clippings/ignored.md')
        self.post('mise/[new].md', 'mise/remove.md')
        self.finish(completed=True)
        tip = self.vault.rev('HEAD')
        self.assertEqual(tip, self.remote_tip())
        self.assertEqual(self.git('rev-list', '--count', f'{self.initial}..HEAD').strip(), b'1')
        self.assertEqual(set(self.git('diff', '--name-only', 'HEAD^', 'HEAD').splitlines()),
                         {b'mise/wiki.md', b'mise/[new].md', b'mise/remove.md'})
        self.assertEqual(self.git('diff', '--cached', '--name-only').strip(), b'script.py')
        self.assertEqual((self.repo / 'mise/meals.md').read_text(), 'edit')

    def test_failed_read_only_and_stale_edits_do_not_sync(self):
        self.put('mise/wiki.md', 'edit')
        self.post('mise/wiki.md', status='error')
        self.finish(completed=True)
        self.post('mise/wiki.md')
        self.finish(completed=True, interrupted=True)
        self.post('mise/wiki.md')
        self.put('mise/wiki.md', 'external edit')
        self.finish(completed=True)
        self.finish(completed=True)
        self.assertEqual(self.vault.rev('HEAD'), self.initial)
        self.assertEqual(self.remote_tip(), self.initial)

    def test_known_terminal_writer_only(self):
        script = self.repo / 'skills/suggest-recipe/scripts/log_meal.py'
        self.put(str(script), '')
        self.put('mise/wiki.md', 'existing unrelated edit')
        self.hooks['on_tool_start']('terminal', {'command': f'python3 {script} tofu'},
                                    **self.key, tool_call_id='log')
        self.put('mise/meals.md', 'logged')
        self.hooks['post_tool_call']('terminal', {'exit_code': 0}, status='ok',
                                     **self.key, tool_call_id='log')
        self.finish(completed=True)
        self.assertEqual(self.remote_tip(), self.vault.rev('HEAD'))
        self.assertEqual(self.git('diff', '--name-only', 'HEAD^', 'HEAD').strip(), b'mise/meals.md')

    def test_never_push_unrelated_commit(self):
        self.put('script.py', 'development')
        self.git('add', 'script.py')
        self.git('commit', '-m', 'manual development')
        self.put('mise/wiki.md', 'edit')
        self.post('mise/wiki.md')
        with self.assertLogs(hook.LOG, level='WARNING'):
            self.finish(completed=True)
        self.assertEqual(self.remote_tip(), self.initial)
        self.assertEqual(self.git('diff', '--name-only').strip(), b'mise/wiki.md')
