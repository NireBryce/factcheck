"""docrefs: helper lookup, skill paths and plain mentions, moved paths,
the bare-count rule with its opt-outs, and quoted-section lookup."""
import unittest

from .helpers import Tree

from factcheck.checks import docrefs


class DocRefs(Tree):
    def setUp(self):
        super().setUp()
        self.write('.agents/scripts/agent.just', 'show:\nwhere:\n')
        self.write('.agents/skills/wiki-sync/SKILL.md', 'x\n')
        self.write('docs/guide.md', '')

    def findings(self, data=None):
        return docrefs.check_docrefs(self.root, self.cfg(data))

    def test_unknown_helper(self):
        self.write('docs/guide.md', 'run `just agent show` and `just agent '
                                    'shipx`.\n')
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].tag, 'UNKNOWN HELPER')

    def test_a_variadic_or_quiet_helper_is_known(self):
        self.write('.agents/scripts/agent.just',
                   'show:\nlessons +paths:\n@where:\n')
        self.write('docs/guide.md', 'run `just agent lessons x` and '
                                    '`just agent where`.\n')
        self.assertEqual(self.findings(), [])

    def test_helper_placeholder_skipped(self):
        self.write('docs/guide.md', 'run `just agent <helper>`.\n')
        self.assertEqual(self.findings(), [])

    def test_skill_path_and_plain_mention(self):
        self.write('docs/guide.md',
                   'see `.agents/skills/nope-x/` and skill nope-y now.\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['UNKNOWN SKILL', 'UNKNOWN SKILL'])

    def test_skill_paths_in_urls_and_local_paths(self):
        link = ('See [the skill](https://github.com/example/other/tree/main/'
                '.agents/skills/thing/).')
        self.write('docs/guide.md', link + '\n')
        self.assertEqual(self.findings(), [])

        self.write('docs/guide.md', '# Guide\n\n' + link + ' See `.agents/skills/thing/`.\n')
        self.assertEqual([(finding.tag, finding.path) for finding in self.findings()],
                         [('UNKNOWN SKILL', 'docs/guide.md:3')])

    def test_skill_paths_in_other_forms_of_url(self):
        for url in ('https://example.com/a_(b)/.agents/skills/thing/',
                    'https://example.com/a,b/.agents/skills/thing/',
                    'github.com/example/other/tree/main/.agents/skills/thing/',
                    'www.example.com/.agents/skills/thing/'):
            for line in (url, f'See [the skill]({url}).'):
                with self.subTest(line=line):
                    self.write('docs/guide.md', line + '\n')
                    self.assertEqual(self.findings(), [])

    def test_local_path_with_a_directory_before_it(self):
        for path in ('../.agents/skills/thing/', './.agents/skills/thing/',
                     'vendor/github.com/.agents/skills/thing/'):
            with self.subTest(path=path):
                self.write('docs/guide.md', f'See `{path}`.\n')
                self.assertEqual([finding.tag for finding in self.findings()],
                                 ['UNKNOWN SKILL'])

    def test_local_skill_path_straight_after_a_url(self):
        for line in ('|https://example.com/a|.agents/skills/thing/|',
                     'https://example.com/a,.agents/skills/thing/',
                     '**https://example.com/a**.agents/skills/thing/'):
            with self.subTest(line=line):
                self.write('docs/guide.md', line + '\n')
                self.assertEqual([finding.tag for finding in self.findings()],
                                 ['UNKNOWN SKILL'])

    def test_skill_file_in_the_docs_scope_is_read_once(self):
        # The default docs scope, **/*.md, covers .agents/skills too.
        self.write('.agents/skills/real/SKILL.md',
                   'see `.agents/skills/nope-x/` now.\n')
        self.assertEqual([finding.tag for finding in self.findings()], ['UNKNOWN SKILL'])

    def test_symlinked_skill_file_is_read_once(self):
        self.write('.agents/skills/real/SKILL.md',
                   'see `.agents/skills/nope-x/` now.\n')
        (self.root / '.agents/skills/real/link.md').symlink_to('SKILL.md')
        (self.root / '.agents/skills/alias').symlink_to('real')
        self.assertEqual([finding.tag for finding in self.findings()], ['UNKNOWN SKILL'])

    def test_every_configured_skills_dir_is_read(self):
        dirs = {'skills': {'dirs': ['.agents/skills', 'extra/skills']}}
        self.write('extra/skills/other-skill/SKILL.md', 'x\n')
        self.write('docs/guide.md',
                   'see `extra/skills/other-skill/` and skill other-skill, '
                   'but not `extra/skills/nope-x/`.\n')
        found = self.findings(dirs)
        self.assertEqual([finding.tag for finding in found],
                         ['UNKNOWN SKILL'])
        self.assertIn("'nope-x' names no directory under .agents/skills, "
                      "extra/skills", found[0].message)

    def test_no_skills_dir_checks_no_skill_mentions(self):
        self.write('docs/guide.md',
                   'files live in /usr/bin; see skill nope-x.\n')
        self.assertEqual(self.findings({'skills': {'dirs': []}}), [])

    def test_plain_skill_requires_hyphen(self):
        self.write('docs/guide.md', 'that skill set is large.\n')
        self.assertEqual(self.findings(), [])

    def test_git_log_line_is_how_a_removed_skill_is_found(self):
        self.write('docs/guide.md',
                   'find it with git log -- .agents/skills/nope-x\n')
        self.assertEqual(self.findings(), [])

    def test_moved_dir_table(self):
        self.write('docs/guide.md', 'guards live in `.claude/hooks/x.sh`.\n')
        findings = self.findings({'docrefs': {
            'moved-dirs': {'.claude/hooks': '.agents/hooks'}}})
        self.assertEqual([finding.tag for finding in findings], ['MOVED PATH'])

    def test_bare_count_flagged_and_opted_out(self):
        self.write('docs/guide.md',
                   'The repo has six modules like this.\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings], ['BARE COUNT'])
        for text in ('The repo has six modules: `a`, `b`, `c`, `d`, `e`, '
                     '`f`.\n',
                     'As of 2026-10-01 the repo has six modules.\n',
                     'It has <!-- count-ok: dated --> six modules.\n',
                     'The two modules ship together.\n'):
            self.write('docs/guide.md', text)
            self.assertEqual(self.findings(), [], text)

    def test_bare_count_with_a_thousands_separator(self):
        for count in ('2,303', '1,200,000'):
            self.write('docs/guide.md', f'We read {count} such files.\n')
            findings = self.findings()
            self.assertEqual([finding.tag for finding in findings],
                             ['BARE COUNT'], count)
            self.assertIn(f"'{count} ...'", findings[0].message)

    def test_the_end_of_a_number_is_not_a_bare_count(self):
        for text in ('It reads Python 3.11 files.', 'All of 2,303 files.',
                     'It has 2.5 files on average.'):
            self.write('docs/guide.md', f'{text}\n')
            self.assertEqual(self.findings(), [], text)

    def test_bare_count_accompanied_by_named_items(self):
        self.write('docs/guide.md',
                   'Three scripts exist: `a.sh`, `b.sh`, `c.sh`.\n')
        self.assertEqual(self.findings(), [])

    def test_bare_count_skips_fences_and_generated_regions(self):
        self.write('docs/guide.md',
                   '```sh\n# six modules live here\n```\n\n'
                   '<!-- generated:x -- from y -->\n\n'
                   '| What | Files |\n|---|---|\n| six modules | 6 |\n\n'
                   '<!-- /generated -->\n')
        self.assertEqual(self.findings(), [])

    def test_quoted_section_lookup(self):
        self.write('docs/target.md', '# T\n\n## The Real Deal\n')
        self.write('docs/guide.md',
                   'Read `docs/target.md` "The Real Deal" section.\n')
        self.assertEqual(self.findings(), [])
        self.write('docs/guide.md',
                   'Read `docs/target.md` "The Fake Deal" section.\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings],
                         ['UNKNOWN SECTION'])

    def test_ambiguous_page_reference_is_skipped(self):
        self.write('docs/x/dup.md', '# A\n\n## One\n')
        self.write('docs/y/dup.md', '# B\n')
        self.write('docs/guide.md', 'Read dup.md "Nothing" section.\n')
        self.assertEqual(self.findings(), [])

    def test_an_empty_noun_list_turns_bare_counts_off(self):
        self.write('docs/guide.md', 'It has five modules.\n')
        self.assertEqual([finding.tag for finding in self.findings()],
                         ['BARE COUNT'])
        self.assertEqual(
            self.findings({'docrefs': {'count-nouns': []}}), [])

    def test_exempt_paths_skip_bare_counts(self):
        # No page is exempt by default; a config names the pages (#20).
        self.write('wiki/thing-history.md', 'six modules moved here.\n')
        self.assertEqual(self.findings(
            {'docrefs': {'exempt': ['-history\\.md$']}}), [])


class Defaults(Tree):
    def findings(self, data=None):
        return docrefs.check_docrefs(self.root, self.cfg(data))

    def test_history_pages_are_no_longer_exempt_by_default(self):
        # A bare count on a `-history.md` page is a finding unless the
        # config exempts the page (#20). `exempt` applies only to BARE
        # COUNT findings.
        self.write('wiki/thing-history.md', 'six modules moved here.\n')
        findings = self.findings()
        self.assertEqual([finding.tag for finding in findings], ['BARE COUNT'])
        found = self.findings({'docrefs': {'exempt': [r'-history\.md$']}})
        self.assertEqual(found, [])



class LineNumbers(Tree):
    """Each finding names the line of the text it is about, including text
    in a sentence that starts on an earlier line."""

    def places(self, text, data=None):
        self.write('.agents/scripts/agent.just', 'show:\n')
        self.write('.agents/skills/real/SKILL.md', 'x\n')
        self.write('docs/target.md', '# T\n')
        self.write('docs/guide.md', text)
        return [(finding.tag, finding.path) for finding in
                docrefs.check_docrefs(self.root, self.cfg(data))]

    def test_mentions(self):
        self.assertEqual(self.places(
            '# G\n\n`just agent nope`\n`old/a.md`\nskill nope-x\n',
            {'docrefs': {'moved-dirs': {'old/': 'new/'}}}),
            [('UNKNOWN HELPER', 'docs/guide.md:3'),
             ('UNKNOWN SKILL', 'docs/guide.md:5'),
             ('MOVED PATH', 'docs/guide.md:4')])

    def test_bare_count_on_a_later_line_of_its_sentence(self):
        self.assertEqual(self.places(
            '# G\n\nFirst. The "nine files" and\n  the tree  holds\n'
            'all six modules.\n\n- item\n- has 12 hosts\n'),
            [('BARE COUNT', 'docs/guide.md:5'),
             ('BARE COUNT', 'docs/guide.md:8')])

    def test_bare_count_after_a_generated_region_and_a_fence(self):
        self.assertEqual(self.places(
            '<!-- generated:x from y -->\nnine files\n<!-- /generated -->\n'
            '\n```\nnine files\n```\n\nIt has six modules.\n'),
            [('BARE COUNT', 'docs/guide.md:9')])

    def test_section_on_a_later_line_of_its_sentence(self):
        self.assertEqual(self.places(
            '# G\n\nOne. Read `docs/target.md`\n"The Fake Deal" section.\n'),
            [('UNKNOWN SECTION', 'docs/guide.md:4')])


if __name__ == '__main__':
    unittest.main()
