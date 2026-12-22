"""Printed findings name their files relative to the repository root
(issue 106), whichever form of path the check built, so a finding's line
is the same in every checkout. A path outside the root prints as given."""
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from factcheck import cli
from factcheck.findings import Finding


def run(*argv):
    out = io.StringIO()
    return cli.main(list(argv), out=out), out.getvalue()


class PrintedPaths(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        # Keep git from finding an enclosing repo or a hook's GIT_DIR.
        env = {name: os.environ.pop(name) for name in list(os.environ)
               if name.startswith('GIT_')}
        self.addCleanup(os.environ.update, env)
        os.environ['GIT_CEILING_DIRECTORIES'] = str(self.root.parent)
        self.addCleanup(os.environ.pop, 'GIT_CEILING_DIRECTORIES', None)
        (self.root / 'docs').mkdir()
        (self.root / 'README.md').write_text(
            '# Demo\n\nSee [the install guide](docs/install.md) and '
            '[usage](docs/usage.md#no-such-heading).\n')
        (self.root / 'docs/usage.md').write_text('# Usage\n')
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        subprocess.run(['git', '-C', str(self.root), 'add', '-A'],
                       check=True)

    def test_links_finding_names_paths_from_the_root(self):
        status, out = run('--root', str(self.root), 'links')
        self.assertEqual(status, 1, out)
        self.assertIn('BROKEN LINK  README.md:3: (docs/install.md) -> '
                      'docs/install.md does not exist\n', out)

    def test_no_check_prints_the_checkout_path(self):
        status, out = run('--root', str(self.root), 'check')
        self.assertEqual(status, 1, out)
        self.assertIn('BROKEN LINK  README.md:3:', out)
        self.assertIn('BROKEN ANCHOR  README.md:3:', out)
        self.assertNotIn(str(self.root), out)


class RepoRelative(unittest.TestCase):
    root = Path('/repo')

    def test_absolute_path_inside_the_root_becomes_relative(self):
        finding = Finding('TAG', '/repo/wiki/page.md', 'message')
        self.assertEqual(cli._repo_relative(finding, self.root).path,
                         'wiki/page.md')

    def test_root_in_the_message_is_dropped(self):
        finding = Finding('BROKEN ANCHOR', '/repo/README.md',
                          '(a.md#x) -> /repo/docs/a.md has no heading '
                          'matching #x; /repository/b.md is elsewhere')
        printed = cli._repo_relative(finding, self.root)
        self.assertEqual(printed.path, 'README.md')
        self.assertEqual(printed.message,
                         '(a.md#x) -> docs/a.md has no heading matching '
                         '#x; /repository/b.md is elsewhere')

    def test_relative_path_and_path_outside_the_root_are_unchanged(self):
        for path in ('wiki/page.md', '/elsewhere/factcheck.toml'):
            with self.subTest(path=path):
                finding = Finding('TAG', path, 'message', review=True)
                self.assertIs(cli._repo_relative(finding, self.root),
                              finding)


if __name__ == '__main__':
    unittest.main()
