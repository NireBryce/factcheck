"""summaries: every tracked file under the configured directory, with the
configured suffix, carries the marker line; defaults.nix and paths with a
`_` component are left out, untracked files are not read, and every part
is config."""
import pathlib
import subprocess
import tempfile

from .helpers import Tree

from factcheck.checks import summaries
from factcheck.config import Config
from factcheck.gitfiles import NotAGitCheckout

DIR = 'flake/modules/packages-config'
# The opening of a real package module from the repository the default
# convention comes from (development/langs/rust/rust.nix): the marker is
# indented inside the module body, not on the first line.
RUST = '''# This is a dirs-as-categories module file, which means its name is its
# filename minus the .nix suffix, and its category is the name of the folder
# it belongs to.
# https://github.com/NireBryce/dirs-as-categories/wiki
{
    nixos = { pkgs, ... }: {
        # package summary: rust -- Rust toolchain (rustc, cargo, rustup, clippy, LSP)
        environment.systemPackages = with pkgs; [
            cargo
        ];
    };
}
'''
UNMARKED = RUST.replace(
    '        # package summary: rust -- Rust toolchain (rustc, cargo, '
    'rustup, clippy, LSP)\n', '')


class Summaries(Tree):
    def setUp(self):
        super().setUp()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)

    def track(self, files):
        for rel, text in files.items():
            self.write(rel, text)
        subprocess.run(['git', '-C', str(self.root), 'add', '-A'],
                       check=True)

    def findings(self, data=None):
        return summaries.check_summaries(self.root, self.cfg(data))

    def test_marked_module_passes(self):
        self.track({f'{DIR}/development/langs/rust/rust.nix': RUST})
        self.assertEqual(self.findings(), [])

    def test_module_without_the_marker_is_reported(self):
        self.track({f'{DIR}/development/langs/rust/rust.nix': UNMARKED})
        found = self.findings()
        self.assertEqual([(item.tag, item.path) for item in found],
                         [('NO PACKAGE SUMMARY',
                           f'{DIR}/development/langs/rust/rust.nix')])
        self.assertFalse(found[0].review)

    def test_defaults_underscore_other_suffixes_and_dirs_are_skipped(self):
        self.track({f'{DIR}/development/defaults.nix': UNMARKED,
                    f'{DIR}/_lib/helpers.nix': UNMARKED,
                    f'{DIR}/development/notes.md': 'no marker\n',
                    'flake/modules/other/x.nix': UNMARKED})
        self.assertEqual(self.findings(), [])

    def test_untracked_file_is_not_read(self):
        self.track({f'{DIR}/a/a.nix': RUST})
        self.write(f'{DIR}/b/b.nix', UNMARKED)
        self.assertEqual(self.findings(), [])

    def test_every_part_is_config(self):
        self.track({'src/tools/build.py': 'print("x")\n',
                    'src/tools/run.py': '"""Runs it."""\n'})
        data = {'summaries': {'dir': 'src/', 'suffix': '.py',
                              'marker': r'^"""', 'tag': 'NO DOCSTRING',
                              'message': 'needs a docstring'}}
        found = self.findings(data)
        self.assertEqual([(item.tag, item.path, item.message)
                          for item in found],
                         [('NO DOCSTRING', 'src/tools/build.py',
                           'needs a docstring')])

    def test_exclusions_are_config(self):
        self.track({f'{DIR}/development/defaults.nix': UNMARKED,
                    f'{DIR}/_lib/helpers.nix': UNMARKED})
        data = {'summaries': {'exclude-files': [],
                              'exclude-underscore': False}}
        self.assertEqual(sorted(item.path for item in self.findings(data)),
                         [f'{DIR}/_lib/helpers.nix',
                          f'{DIR}/development/defaults.nix'])

    def test_outside_a_git_checkout_it_cannot_run(self):
        # The runner reports this as a check that could not run (exit 2).
        with tempfile.TemporaryDirectory() as outside:
            root = pathlib.Path(outside)
            with self.assertRaises(NotAGitCheckout):
                summaries.check_summaries(root, Config(root, {}))
