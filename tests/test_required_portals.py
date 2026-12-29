"""Fixture tests for plugins/required_portals.py, the `required-portals`
check: a page of the scope without the portal, with text above it, and a
scope that matches nothing."""
import pathlib

from factcheck.testing import Tree, run_check

PLUGIN = pathlib.Path(__file__).resolve().parents[1] / 'plugins' / 'required_portals.py'
CONFIG = {
    'plugins': {'load': [str(PLUGIN)]},
    'scopes': {'notice': ['wiki/**/*.md'], 'notice-exclude': ['wiki/skip.md']},
    'required-portals': {'notice': {'scope': 'notice',
                                   'above': ['^_Last modified: ']}},
}
BLOCK = '<!-- block:notice -->\nAn LLM wrote this.\n<!-- /block:notice -->\n'


class RequiredBlocks(Tree):
    def findings(self, config=CONFIG):
        return run_check('required-portals', self.root, config)

    def tags(self, config=CONFIG):
        return [item.tag for item in self.findings(config)]

    def test_block_under_title_and_date_passes(self):
        self.write('wiki/page.md',
                   f'# Page\n\n_Last modified: 2026-01-15_\n\n{BLOCK}\nText.\n')
        self.assertEqual(self.findings(), [])

    def test_page_without_block_is_found(self):
        self.write('wiki/page.md', '# Page\n\nText.\n')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['MISSING PORTAL'])
        self.assertTrue(found[0].path.endswith('wiki/page.md'))

    def test_text_above_block_is_found(self):
        self.write('wiki/page.md', f'# Page\n\nIntro first.\n\n{BLOCK}')
        found = self.findings()
        self.assertEqual([item.tag for item in found], ['PORTAL POSITION'])
        self.assertTrue(found[0].path.endswith('wiki/page.md:3'))

    def test_block_inside_a_fence_does_not_count(self):
        self.write('wiki/page.md', f'# Page\n\n```md\n{BLOCK}```\n')
        self.assertEqual(self.tags(), ['MISSING PORTAL'])

    def test_unclosed_block_is_found(self):
        self.write('wiki/page.md', '# Page\n\n<!-- block:notice -->\nText.\n')
        self.assertEqual(self.tags(), ['MISSING PORTAL'])

    def test_excluded_page_is_not_checked(self):
        self.write('wiki/page.md', f'# Page\n\n{BLOCK}')
        self.write('wiki/skip.md', '# Skip\n')
        self.assertEqual(self.findings(), [])

    def test_scope_matching_nothing_is_found(self):
        self.assertEqual(self.tags(), ['REQUIRED PORTALS CONFIG'])

    def test_missing_scope_setting_is_found(self):
        config = {**CONFIG, 'required-portals': {'notice': {}}}
        self.assertEqual(self.tags(config), ['REQUIRED PORTALS CONFIG'])
