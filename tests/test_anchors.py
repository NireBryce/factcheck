"""anchors: link fragments that do and don't match a heading, with the
slugs GitHub generates."""
import unittest

from .helpers import Tree

from factcheck.checks import anchors

PAGE = """# Page

## The two apps

content

## Setup

## Setup
"""


class Anchors(Tree):
    def findings(self):
        return anchors.check_anchors(self.root, self.cfg())

    def test_clean(self):
        self.write('docs/page.md', PAGE)
        self.write('docs/a.md',
                   '# Page\n'
                   '[apps](page.md#the-two-apps)\n'
                   '[here](#page)\n'
                   '[plain](page.md)\n')
        self.assertEqual(self.findings(), [])

    def test_broken_anchor(self):
        self.write('docs/page.md', PAGE)
        self.write('docs/a.md', '[x](page.md#the-two-apps-)\n')
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].tag, 'BROKEN ANCHOR')

    def test_repeated_heading_counter(self):
        # The second `## Setup` renders as #setup-1 on GitHub.
        self.write('docs/page.md', PAGE)
        self.write('docs/a.md', '[s](page.md#setup-1)\n')
        self.assertEqual(self.findings(), [])

    def test_no_finding_for_a_file_links_already_reports(self):
        self.write('docs/a.md', '[x](no-page.md#section)\n')
        self.assertEqual(self.findings(), [])

    def test_slug_punctuation_case(self):
        self.write('docs/page.md', '# P\n\n## `VMs/_lib/libvirt-vm.nix`\n')
        self.write('docs/a.md', '[x](page.md#vms_liblibvirt-vmnix)\n')
        self.assertEqual(self.findings(), [])

    def test_a_fragment_on_a_code_file_is_not_a_heading(self):
        # GitHub's file view gives code files line anchors (#L12).
        self.write('src/app.py', 'def handler(): pass\n')
        self.write('docs/a.md', '[code](../src/app.py#L1)\n')
        self.assertEqual(self.findings(), [])

    def test_a_fragment_on_a_directory_is_skipped(self):
        self.write('src/app.py', 'x\n')
        self.write('docs/a.md', '[dir](../src/#x)\n')
        self.assertEqual(self.findings(), [])

    def test_a_titled_link_still_has_its_fragment_checked(self):
        self.write('docs/page.md', PAGE)
        self.write('docs/a.md',
                   '[ok](page.md#setup "Setup")\n'
                   '[bad](page.md#nowhere "Nowhere")\n')
        found = self.findings()
        self.assertEqual([finding.tag for finding in found],
                         ['BROKEN ANCHOR'])
        self.assertIn('#nowhere', found[0].message)


class AnchorsOutsideCodeOnly(Tree):
    def test_fragment_in_code_is_not_checked(self):
        self.write('docs/a.md', '# A\n\nSee `[x](#nowhere)` and\n\n'
                   '```\n[y](#nowhere)\n```\n')
        self.assertEqual(anchors.check_anchors(self.root, self.cfg()), [])


if __name__ == '__main__':
    unittest.main()
