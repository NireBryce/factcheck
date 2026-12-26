"""Fixture tests for plugins/retells.py: the `retells` check fails when a
skill section, or the page section that retells it, changed since the two
were compared, and `fix-retells` records a comparison."""
import contextlib
import io
import pathlib

from factcheck import fixers
from factcheck.config import Config
from factcheck.testing import Tree, run_check

PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins' / 'retells.py'
CONFIG = {'plugins': {'load': [str(PLUGIN)]},
          'scopes': {'docs': ['wiki/*.md']}}
SKILL = ('# Landing work\n\n## Merge\n\nMerge with a merge commit.\n\n'
         '### Pin it\n\nName the commit.\n\n## Release\n\nTag `main`.\n')
PAGE = ('# Guide\n\nIntro.\n\n## Merge a PR\n\n{marker}\n\n'
        'Choose a merge commit.\n\n## Other\n\nText.\n')


class Retells(Tree):
    def setUp(self):
        super().setUp()
        self.skill(SKILL)
        self.page('<!-- retells: ship#merge -->')

    def skill(self, text):
        self.write('.agents/skills/ship/SKILL.md', text)

    def page(self, marker):
        self.write('wiki/guide.md', PAGE.format(marker=marker))

    def findings(self):
        return run_check('retells', self.root, CONFIG)

    def tags(self):
        return [item.tag for item in self.findings()]

    def record(self):
        self.findings()  # loads the plugin, which registers the fixer
        with contextlib.redirect_stdout(io.StringIO()):
            return fixers.FIXERS['fix-retells'](
                self.root, Config(self.root, CONFIG),
                [str(self.root / 'wiki/guide.md')])

    def edit(self, rel, old, new):
        path = self.root / rel
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def test_unrecorded_marker_is_found_until_recorded(self):
        self.assertEqual(self.tags(), ['STALE RETELLING'])
        self.assertEqual(self.record(), 0)
        self.assertEqual(self.findings(), [])

    def test_a_changed_skill_section_is_found(self):
        self.record()
        self.edit('.agents/skills/ship/SKILL.md', 'Name the commit',
                  'Name the head commit')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['STALE RETELLING'])
        self.assertIn('the skill changed', found[0].message)

    def test_a_changed_page_section_is_found(self):
        self.record()
        self.edit('wiki/guide.md', 'Choose a merge commit', 'Choose squash')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['STALE RETELLING'])
        self.assertIn('this section changed', found[0].message)

    def test_other_sections_and_rewrapping_pass(self):
        self.record()
        self.edit('.agents/skills/ship/SKILL.md', 'Tag `main`', 'Tag it')
        self.edit('.agents/skills/ship/SKILL.md', 'with a merge',
                  'with a\nmerge')
        self.edit('wiki/guide.md', '\nText.', '\nOther text.')
        self.assertEqual(self.findings(), [])

    def test_a_marker_for_the_whole_skill_covers_every_section(self):
        self.page('<!-- retells: ship -->')
        self.record()
        self.assertEqual(self.findings(), [])
        self.edit('.agents/skills/ship/SKILL.md', 'Tag `main`', 'Tag it')
        self.assertEqual(self.tags(), ['STALE RETELLING'])

    def test_two_markers_in_a_section_are_both_recorded(self):
        self.page('<!-- retells: ship#merge -->\n<!-- retells: ship#release -->')
        self.assertEqual(self.tags(), ['STALE RETELLING'] * 2)
        self.record()
        self.assertEqual(self.findings(), [])

    def test_broken_markers_are_found_and_not_recorded(self):
        for marker in ('<!-- retells: gone -->',
                       '<!-- retells: ship#no-such-heading -->',
                       '<!-- retells: ship#merge skill=xyz -->',
                       '<!-- retells: -->'):
            with self.subTest(marker=marker):
                self.page(marker)
                self.assertEqual(self.tags(), ['BROKEN RETELLING'])
                self.assertEqual(self.record(), 1)
                self.assertIn(marker,
                              (self.root / 'wiki/guide.md').read_text())

    def test_a_marker_in_a_fence_is_an_example(self):
        self.page('```md\n<!-- retells: gone -->\n```')
        self.assertEqual(self.findings(), [])
