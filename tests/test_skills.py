"""skills: mentions compared with the skill directories, in both word
orders, and text that is not a mention."""
import unittest

from .helpers import Tree

from factcheck.checks import skills


class Skills(Tree):
    def setUp(self):
        super().setUp()
        self.write('.agents/skills/wiki-sync/SKILL.md', 'x\n')
        self.write('docs/guide.md', '')

    def findings(self, data=None):
        return skills.check_skills(self.root, self.cfg(data))

    def test_both_word_orders_pass_for_a_real_skill(self):
        self.write('docs/guide.md',
                   'use skill `wiki-sync` first; it is the `wiki-sync` '
                   'skill.\n')
        self.assertEqual(self.findings(), [])

    def test_unknown_skill(self):
        self.write('docs/guide.md', 'use skill `wiki-sync` or `ship-lint` '
                                    'skill.\n')
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertIn("'ship-lint'", findings[0].message)

    def test_plain_backtick_name_is_not_a_mention(self):
        # "the `name`" without the word skill is not a mention, because
        # most backticked words are code.
        self.write('docs/guide.md', 'run `wiki-sync`.\n')
        self.assertEqual(self.findings(), [])

    def test_no_skills_dir_means_mentions_are_findings(self):
        import shutil
        shutil.rmtree(self.root / '.agents')
        self.write('docs/guide.md', 'skill `wiki-sync`\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['UNKNOWN SKILL'])

    def test_dirs_are_configurable(self):
        self.write('skills/other/SKILL.md', 'x\n')
        self.write('docs/guide.md', 'skill `other`\n')
        self.assertEqual(
            self.findings({'skills': {'dirs': ['skills']}}), [])


if __name__ == '__main__':
    unittest.main()
