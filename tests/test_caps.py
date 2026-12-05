"""caps: a page over its word limit, limits named by another setting, the
`fix` hint, and the config mistakes that would otherwise pass silently."""
from .helpers import Tree

from factcheck.checks.caps import check_caps

SHORT = '# Page\n\none two three\n'          # 5 words
LONG = '# Page\n\n' + 'word ' * 50 + '\n'    # 52 words


class Caps(Tree):
    def findings(self, data):
        return check_caps(self.root, self.cfg(data))

    def test_no_caps_configured_is_clean(self):
        self.write('docs/page.md', LONG)
        self.assertEqual(self.findings({}), [])

    def test_page_under_its_cap_passes(self):
        self.write('docs/page.md', SHORT)
        self.assertEqual(self.findings({'caps': {'docs/page.md': 10}}), [])

    def test_page_over_its_cap_fails(self):
        self.write('docs/page.md', LONG)
        found = self.findings({'caps': {'docs/page.md': 10}})
        self.assertEqual([finding.tag for finding in found], ['OVER CAP'])
        self.assertIn('52 words, over its 10-word cap', found[0].message)

    def test_count_matches_wc_w(self):
        self.write('docs/page.md', '# A  b\n\n_c_ d-e  `f g`\n')
        found = self.findings({'caps': {'docs/page.md': 6}})
        self.assertIn('7 words', found[0].message)

    def test_limit_named_by_another_setting(self):
        self.write('docs/page.md', LONG)
        data = {'siblings': {'required-words': 20},
                'caps': {'docs/page.md': 'siblings.required-words'}}
        found = self.findings(data)
        self.assertEqual([finding.tag for finding in found], ['OVER CAP'])
        self.assertIn('20-word cap from `siblings.required-words`',
                      found[0].message)

    def test_fix_command_is_named(self):
        self.write('docs/page.md', LONG)
        data = {'caps': {'docs/page.md': {'words': 10,
                                          'fix': 'just rotate'}}}
        self.assertIn('run `just rotate`', self.findings(data)[0].message)

    def test_glob_caps_every_matching_page(self):
        self.write('docs/a.md', LONG)
        self.write('docs/b.md', SHORT)
        self.write('other/c.md', LONG)
        found = self.findings({'caps': {'docs/*.md': 10}})
        self.assertEqual([finding.path for finding in found], ['docs/a.md'])

    def test_unset_setting_is_a_config_finding(self):
        self.write('docs/page.md', SHORT)
        found = self.findings({'caps': {'docs/page.md': 'siblings.nope'}})
        self.assertEqual([finding.tag for finding in found], ['CAP CONFIG'])

    def test_bad_value_is_a_config_finding(self):
        self.write('docs/page.md', SHORT)
        for value in (True, 1.5, {'fix': 'x'}, 'nodot'):
            found = self.findings({'caps': {'docs/page.md': value}})
            self.assertEqual([finding.tag for finding in found],
                             ['CAP CONFIG'], value)

    def test_non_positive_limit_is_a_config_finding(self):
        self.write('docs/page.md', SHORT)
        for value in (0, -1):
            found = self.findings({'caps': {'docs/page.md': value}})
            self.assertEqual([finding.tag for finding in found],
                             ['CAP CONFIG'], value)

    def test_name_pointing_at_a_non_table_or_non_number(self):
        self.write('docs/page.md', SHORT)
        for data in ({'title': 'x'}, {'s': {'k': 'ten'}}, {'s': {'k': True}},
                     {'s': {'k': -5}}):
            name = 'title.x' if 'title' in data else 's.k'
            found = self.findings({**data, 'caps': {'docs/page.md': name}})
            self.assertEqual([finding.tag for finding in found],
                             ['CAP CONFIG'], data)

    def test_caps_that_is_not_a_table_is_a_config_finding(self):
        self.write('docs/page.md', SHORT)
        found = self.findings({'caps': 5})
        self.assertEqual([finding.tag for finding in found], ['CAP CONFIG'])

    def test_non_string_fix_is_a_config_finding(self):
        self.write('docs/page.md', LONG)
        found = self.findings({'caps': {'docs/page.md': {
            'words': 10, 'fix': 5}}})
        self.assertEqual([finding.tag for finding in found], ['CAP CONFIG'])

    def test_page_at_exactly_its_cap_passes(self):
        self.write('docs/page.md', SHORT)
        self.assertEqual(self.findings({'caps': {'docs/page.md': 5}}), [])

    def test_no_fix_means_no_fix_text(self):
        self.write('docs/page.md', LONG)
        found = self.findings({'caps': {'docs/page.md': 10}})
        self.assertNotIn('run `', found[0].message)

    def test_undecodable_page_is_counted_not_fatal(self):
        self.write('docs/page.md', SHORT)
        (self.root / 'docs/page.md').write_bytes(b'\xff\xfe one two\n')
        self.assertEqual(self.findings({'caps': {'docs/page.md': 10}}), [])

    def test_glob_matching_no_page_is_a_config_finding(self):
        self.write('docs/page.md', SHORT)
        found = self.findings({'caps': {'docs/typo.md': 10}})
        self.assertEqual([finding.tag for finding in found], ['CAP CONFIG'])
        self.assertIn('matches no page', found[0].message)
