import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[1] / '.githooks/pre-commit'
LINTER = 'skills/kitchen-wiki/scripts/lint.py'
WIKI = 'mise/wiki/page.md'
SKILL = 'skills/example/SKILL.md'


class PreCommitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Hook Test')
        self.git('config', 'user.email', 'hook-test@example.invalid')
        self.git('config', 'core.hooksPath', '.githooks')
        (self.repo / '.githooks').mkdir()
        shutil.copyfile(HOOK, self.repo / '.githooks/pre-commit').chmod(0o755)
        self.put(WIKI, 'good')
        self.put(SKILL, 'good')
        self.put(LINTER, 'from pathlib import Path\n'
                         'import os, sys\n'
                         'assert "KITCHEN_VAULT" not in os.environ\n'
                         'assert sys.argv[1] == "--vault"\n'
                         'assert (Path(sys.argv[2]) / "wiki/page.md").read_text() != "bad"\n')
        self.put('tests/test_fixture.py', 'import unittest\n'
                 'from pathlib import Path\n'
                 'class Fixture(unittest.TestCase):\n'
                 '    def test_skill(self):\n'
                 '        self.assertNotEqual(Path("skills/example/SKILL.md").read_text(), "bad")\n')
        self.git('add', '.')
        result = self.git('commit', '-qm', 'initial')
        self.assertIn('running Mise lint', result.stdout)
        self.assertIn('running unit tests', result.stdout)
        self.initial = self.git('rev-parse', 'HEAD').stdout

    def git(self, *args, check=True):
        return subprocess.run(['git', *args], cwd=self.repo, check=check,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                              env=dict(os.environ, KITCHEN_VAULT='/not-the-commit-vault'))

    def put(self, path, text):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)

    def assert_blocked(self, result, check_name):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(f'{check_name} failed; commit blocked', result.stdout)
        self.assertEqual(self.git('rev-parse', 'HEAD').stdout, self.initial)

    def test_staged_lint_failure_cannot_be_hidden_by_unstaged_fix(self):
        self.put(WIKI, 'bad')
        self.git('add', WIKI)
        self.put(WIKI, 'fixed only in working tree')
        self.assert_blocked(self.git('commit', '-qm', 'bad wiki', check=False), 'Mise lint')
        self.assertEqual(self.git('show', f':{WIKI}').stdout, 'bad')
        self.assertEqual((self.repo / WIKI).read_text(), 'fixed only in working tree')

    def test_staged_test_failure_cannot_be_hidden_by_unstaged_fix(self):
        self.put(SKILL, 'bad')
        self.git('add', SKILL)
        self.put(SKILL, 'fixed only in working tree')
        self.assert_blocked(self.git('commit', '-qm', 'bad skill', check=False), 'unit tests')

    def test_path_only_commit_excludes_other_staged_files(self):
        self.put(SKILL, 'bad')
        self.git('add', SKILL)
        self.put(WIKI, 'valid wiki edit')
        result = self.git('commit', '-qm', 'wiki only', '--only', '--', WIKI)
        self.assertIn('running Mise lint', result.stdout)
        self.assertNotIn('running unit tests', result.stdout)
        self.assertEqual(self.git('diff', '--cached', '--name-only').stdout.splitlines(), [SKILL])

    def test_mixed_commit_runs_both_checks_before_blocking(self):
        self.put(WIKI, 'bad')
        self.put(SKILL, 'bad')
        self.git('add', WIKI, SKILL)
        result = self.git('commit', '-qm', 'bad mixed commit', check=False)
        self.assert_blocked(result, 'Mise lint')
        self.assertIn('unit tests failed; commit blocked', result.stdout)

    def test_unrelated_commit_skips_checks(self):
        self.put('README.md', 'docs')
        self.git('add', 'README.md')
        result = self.git('commit', '-qm', 'documentation')
        self.assertNotIn('pre-commit: running', result.stdout)