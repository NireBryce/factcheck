"""rules: frontmatter shape, dead globs (tracked, not just on disk), and
the pointer-file requirement."""
import subprocess
import unittest

from .helpers import Tree

from factcheck.checks import rules

GOOD = '''---
paths:
  - "src/**/*.nix"
  - "**/*.{sh,py}"
---

# A rule
'''


class Rules(Tree):
    def setUp(self):
        super().setUp()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        self.write('src/a/b.nix', '{ }\n')
        self.write('tools/run.sh', 'true\n')
        self.write('AGENTS.md', 'Rules: `.agents/rules/good.md`.\n')
        self.write('.agents/rules/good.md', GOOD)
        subprocess.run(['git', '-C', str(self.root), 'add', '-A'], check=True)

    def findings(self, data=None):
        return rules.check_rules(self.root, self.cfg(data))

    def test_clean(self):
        self.assertEqual(self.findings(), [])

    def test_symlinked_rule_file_is_not_read(self):
        (self.root / '.agents/rules/link.md').symlink_to('good.md')
        (self.root / '.agents/linked-rules').symlink_to('rules')
        self.assertEqual([path.name for path in
                          rules.rule_files(self.root, '.agents/rules')],
                         ['good.md'])

    def test_dead_glob(self):
        self.write('.agents/rules/good.md',
                   GOOD.replace('src/**/*.nix', 'nope/**'))
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].tag, 'DEAD RULE GLOB')
        self.assertIn("'nope/**'", findings[0].message)

    def test_untracked_match_is_dead(self):
        # The file is on disk but not in git, so it is missing from every
        # clone, and the rule would never load there.
        self.write('src/other.nix', '{ }\n')
        self.write('.agents/rules/good.md',
                   GOOD.replace('src/**/*.nix', 'src/other.nix'))
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['DEAD RULE GLOB'])

    def test_unlisted_rule(self):
        self.write('AGENTS.md', 'nothing here\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['UNLISTED RULE'])

    def test_missing_pointer_is_one_finding(self):
        (self.root / 'AGENTS.md').unlink()
        found = self.findings()
        self.assertEqual([finding.tag for finding in found],
                         ['MISSING POINTER'])
        self.assertIn('AGENTS.md', found[0].path)

    def test_configured_pointer_is_read(self):
        (self.root / 'AGENTS.md').unlink()
        self.write('docs/POINTER.md', 'Rules: `.agents/rules/good.md`.\n')
        self.assertEqual(
            self.findings({'rules': {'pointer': 'docs/POINTER.md'}}), [])

    def test_no_frontmatter(self):
        self.write('.agents/rules/good.md', '# just prose\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['RULE FRONTMATTER'])

    def test_empty_paths(self):
        self.write('.agents/rules/good.md', '---\npaths:\n---\n\n# r\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['RULE FRONTMATTER'])

    def test_unknown_field(self):
        self.write('.agents/rules/good.md',
                   '---\npaths:\n  - "src/**/*.nix"\ndescription: d\n---\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['RULE FRONTMATTER'])

    def test_dir_and_pointer_are_configurable(self):
        self.write('docs/rules/x.md',
                   GOOD.replace('src/**/*.nix', 'src/**/*.nix'))
        self.write('GUIDE.md', 'see `docs/rules/x.md`\n')
        self.write('.agents/rules/good.md', GOOD)
        findings = self.findings({'rules': {'dir': 'docs/rules',
                                            'pointer': 'GUIDE.md'}})
        self.assertEqual(findings, [])

    def test_a_finding_names_its_line_in_the_frontmatter(self):
        self.write('.agents/rules/good.md',
                   '---\npaths:\n\n  - "src/**"\n  - bare\n  - "nope/**"\n'
                   '---\n')
        self.assertEqual(
            [(finding.tag, finding.path) for finding in self.findings()],
            [('RULE FRONTMATTER', '.agents/rules/good.md:5'),
             ('DEAD RULE GLOB', '.agents/rules/good.md:6')])


if __name__ == '__main__':
    unittest.main()
