"""Scope resolution: globs, excludes, dedupe, and the two rules for walking
the tree (no symlinks, nothing under .git), plus where the config file is
looked for."""
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from factcheck.config import Config, ConfigError, load, without_symlinks

from .helpers import Tree


class Scopes(Tree):
    def test_glob_and_literal_patterns(self):
        self.write('docs/a.md')
        self.write('docs/b.md')
        self.write('AGENTS.md')
        cfg = Config(self.root, {'scopes': {'docs': ['docs/*.md', 'AGENTS.md']}})
        rels = [path.name for path in cfg.scope('docs')]
        self.assertEqual(rels, ['AGENTS.md', 'a.md', 'b.md'])

    def test_doublestar_includes_top_level_files(self):
        self.write('wiki/top.md')
        self.write('wiki/sub/nested.md')
        cfg = Config(self.root, {'scopes': {'pages': ['wiki/**/*.md']}})
        rels = [path.relative_to(self.root).as_posix()
                for path in cfg.scope('pages')]
        self.assertEqual(rels, ['wiki/sub/nested.md', 'wiki/top.md'])

    def test_symlinks_are_never_returned(self):
        self.write('real.md')
        (self.root / 'link.md').symlink_to(self.root / 'real.md')
        cfg = Config(self.root)
        self.assertEqual([path.name for path in cfg.scope('docs')],
                         ['real.md'])

    def test_without_symlinks_drops_linked_files_and_directories(self):
        self.write('docs/a.md', '')
        self.write('docs/sub/b.md', '')
        (self.root / 'docs/link.md').symlink_to('a.md')
        (self.root / 'docs/linked').symlink_to('sub')
        docs = self.root / 'docs'
        self.assertEqual(
            [path.relative_to(docs).as_posix()
             for path in without_symlinks(docs.rglob('*.md'), docs)],
            ['a.md', 'sub/b.md'])

    def test_git_is_never_descended_into(self):
        self.write('.git/objects/xx.md')
        self.write('docs/a.md')
        cfg = Config(self.root, {'scopes': {'docs': ['**/*.md']}})
        self.assertEqual([path.name for path in cfg.scope('docs')], ['a.md'])

    def test_the_walk_does_not_enter_git(self):
        # A repository's history is under .git, so walking into it would
        # make every scope slow.
        self.write('.git/objects/ab/cdef')
        self.write('docs/a.md')
        visited = []
        real_walk = os.walk

        def recording_walk(top, *args, **kwargs):
            for entry in real_walk(top, *args, **kwargs):
                visited.append(os.path.relpath(entry[0], self.root))
                yield entry
        with mock.patch('factcheck.config.os.walk', recording_walk):
            Config(self.root).scope('docs')
        self.assertIn('docs', visited)
        self.assertFalse([name for name in visited
                          if name.split(os.sep)[0] == '.git'], visited)

    def test_a_symlinked_directory_is_not_entered(self):
        self.write('real/a.md')
        (self.root / 'linked').symlink_to(self.root / 'real')
        cfg = Config(self.root)
        self.assertEqual(
            [path.relative_to(self.root).as_posix()
             for path in cfg.scope('docs')], ['real/a.md'])

    def test_dedupe_and_sort(self):
        self.write('a.md')
        cfg = Config(self.root, {'scopes': {'docs': ['a.md', '**/*.md']}})
        self.assertEqual([path.name for path in cfg.scope('docs')], ['a.md'])

    def test_unknown_scope_is_empty(self):
        cfg = Config(self.root)
        self.assertEqual(cfg.scope('pages'), [])


class Excludes(Tree):
    def write_docs(self):
        self.write('docs/keep.md')
        self.write('docs/generated/skip.md')
        self.write('README.md')

    def test_per_scope_exclude(self):
        self.write_docs()
        cfg = Config(self.root, {'scopes': {
            'docs': ['**/*.md'],
            'docs-exclude': ['docs/generated/**']}})
        rels = [path.relative_to(self.root).as_posix()
                for path in cfg.scope('docs')]
        self.assertEqual(rels, ['README.md', 'docs/keep.md'])

    def test_global_exclude_hits_every_scope(self):
        self.write_docs()
        self.write('other.md')
        cfg = Config(self.root, {'scopes': {
            'exclude': ['docs/generated/**'],
            'docs': ['**/*.md'],
            'pages': ['docs/**/*.md']}})
        self.assertEqual([path.name for path in cfg.scope('docs')],
                         ['README.md', 'keep.md', 'other.md'])
        self.assertEqual([path.name for path in cfg.scope('pages')],
                         ['keep.md'])

    def test_exclude_wins_over_include(self):
        self.write('a.md')
        cfg = Config(self.root, {'scopes': {
            'docs': ['a.md'], 'exclude': ['a.md']}})
        self.assertEqual(cfg.scope('docs'), [])

    def test_exclude_leaves_the_walker_rules_alone(self):
        # Setting an exclude must not bring symlinks or .git back in.
        self.write('real.md')
        self.write('.git/objects/xx.md')
        (self.root / 'link.md').symlink_to(self.root / 'real.md')
        cfg = Config(self.root, {'scopes': {'docs': ['**/*.md']}})
        self.assertEqual([path.name for path in cfg.scope('docs')],
                         ['real.md'])

    def test_brace_alternation_and_literal_brackets(self):
        self.write('docs/a.md')
        self.write('docs/b.md')
        self.write('docs/c[1].md')
        cfg = Config(self.root, {'scopes': {
            'docs': ['docs/{a,b}.md']}})
        self.assertEqual(sorted(path.name for path in cfg.scope('docs')),
                         ['a.md', 'b.md'])


class Discovery(Tree):
    def test_new_location_is_read(self):
        self.write('.agents/factcheck', '[probe]\nseen = true\n')
        self.assertEqual(load(self.root).section('probe'), {'seen': True})

    def test_legacy_factcheck_toml_still_read(self):
        self.write('factcheck.toml', '[probe]\nseen = true\n')
        self.assertEqual(load(self.root).section('probe'), {'seen': True})

    def test_new_location_wins_over_legacy(self):
        self.write('.agents/factcheck', '[probe]\nseen = "new"\n')
        self.write('factcheck.toml', '[probe]\nseen = "legacy"\n')
        self.assertEqual(load(self.root).section('probe'), {'seen': 'new'})

    def test_explicit_path_wins_over_both(self):
        self.write('.agents/factcheck', '[probe]\nseen = "new"\n')
        self.write('elsewhere.toml', '[probe]\nseen = "explicit"\n')
        cfg = load(self.root, str(self.root / 'elsewhere.toml'))
        self.assertEqual(cfg.section('probe'), {'seen': 'explicit'})

    def test_source_names_the_file_it_parsed(self):
        self.write('.agents/factcheck', '[probe]\nseen = true\n')
        self.assertTrue(load(self.root).source.name.endswith('factcheck'))
        self.assertIsNone(Config(self.root).source)

    def test_missing_file_is_defaults(self):
        cfg = load(self.root)
        self.assertEqual(cfg.data, {})


class Locations(Tree):
    # The order issue #178 sets, written out so that a change to
    # CONFIG_FILES has to be made here too.
    PATHS = ['.agents/factcheck', '.agents/.factcheck',
             '.agents/factcheck/factcheck', '.agents/factcheck/.factcheck',
             '.agents/.factcheck/factcheck', '.agents/.factcheck/.factcheck',
             'factcheck/factcheck', 'factcheck/.factcheck',
             '.factcheck/factcheck', '.factcheck/.factcheck',
             'factcheck.toml']

    def seen(self, files):
        """The `[probe] seen` setting of a new repository holding `files`,
        each with its own path as the setting."""
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            for rel in files:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(f'[probe]\nseen = "{rel}"\n')
            return load(root).section('probe').get('seen')

    def test_each_location_is_read(self):
        for rel in self.PATHS:
            with self.subTest(path=rel):
                self.assertEqual(self.seen([rel]), rel)

    def test_an_earlier_location_wins(self):
        for position, earlier in enumerate(self.PATHS):
            for later in self.PATHS[position + 1:]:
                if later.startswith(earlier + '/'):
                    continue  # one path can't be a file and a directory
                with self.subTest(earlier=earlier, later=later):
                    self.assertEqual(self.seen([later, earlier]), earlier)

    def test_a_directory_with_no_config_in_it_is_passed_over(self):
        for rel in ('.agents/factcheck', '.agents/.factcheck', 'factcheck',
                    '.factcheck'):
            self.write(f'{rel}/notes.md', 'Not a config.\n')
        self.assertEqual(load(self.root).data, {})
        self.write('factcheck.toml', '[probe]\nseen = true\n')
        self.assertEqual(load(self.root).section('probe'), {'seen': True})

    def test_a_bad_file_at_any_location_is_an_error(self):
        for rel in self.PATHS[1:3]:
            with self.subTest(path=rel), \
                    tempfile.TemporaryDirectory() as directory:
                path = pathlib.Path(directory, rel)
                path.parent.mkdir(parents=True)
                path.write_text('[plugins\n')
                with self.assertRaisesRegex(ConfigError, 'not valid TOML'):
                    load(pathlib.Path(directory))


class Disabled(unittest.TestCase):
    def test_disabled_list(self):
        cfg = Config(None, {'checks': {'disabled': ['dates', 'siblings']}})
        self.assertEqual(cfg.disabled(), {'dates', 'siblings'})


if __name__ == '__main__':
    unittest.main()
