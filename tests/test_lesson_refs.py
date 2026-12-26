"""lesson-refs: cited lesson numbers, and Homes that cite their lesson.

The entries and most citations are copied from nixos-configs, the
repository whose lessons other files cite by number."""
import subprocess
import unittest

from .helpers import Tree

from factcheck.bundled import lesson_refs

INDEX = '''# Lessons learned

- **§1** [A tool that reports success has not been tested](lessons/1-a.md) — test a checker against a case it should catch. Home: AGENTS.md "Before calling it done"; skill `agent-scripts`. Enforced: none.
- **§2** Pipes hide a failure — read the exit status. Home: `scripts/check.sh`. Enforced: none.
- **§3** Look at the machine — ask what it runs. Home: AGENTS.md "State". Enforced: none.
'''


class LessonRefs(Tree):
    def setUp(self):
        super().setUp()
        self.write('docs/lessons.md', INDEX)

    def findings(self, refs=None, **lessons):
        for args in (['init', '-q'], ['add', '-A']):
            subprocess.run(['git', '-C', str(self.root), *args], check=True)
        return lesson_refs.check_lesson_refs(self.root, self.cfg({
            'lessons': {'page': 'docs/lessons.md', **lessons},
            'lesson-refs': refs or {}}))

    def seen(self, refs=None, **lessons):
        return [(finding.tag, finding.path)
                for finding in self.findings(refs, **lessons)]


class CitedNumbers(LessonRefs):
    def test_a_number_that_the_index_lacks(self):
        self.write('AGENTS.md', 'Read the output (§2).\nAsk first (§9).\n')
        self.write('flake/a.nix', '# the user said so, §12\n')
        self.assertEqual(self.seen(), [
            ('UNKNOWN LESSON', 'AGENTS.md:2'),
            ('UNKNOWN LESSON', 'flake/a.nix:1')])

    def test_citations_of_real_lessons_are_clean(self):
        self.write('AGENTS.md', 'As *evaluates* (§1,\n§3). See §§1, 2 and 3; '
                                '§§1–3; §§1-3; "§1 and §2".\n')
        self.assertEqual(self.seen(), [])

    def test_each_number_of_a_list_is_read(self):
        self.write('a.md', '§§36, 37, 40, 41\n§§1–18\n§§2 and §7\n')
        self.assertEqual(
            [finding.message.split()[0] for finding in self.findings()],
            ['§36', '§37', '§40', '§41', '§18', '§7'])

    def test_a_number_after_one_marker_is_not_a_list(self):
        self.write('a.md', 'By §2, 10 files changed. §3 and 40 others.\n')
        self.assertEqual(self.seen(), [])

    def test_a_section_with_a_decimal_part_is_no_lesson(self):
        self.write('a.md', 'RFC 5321 §4.1.2 and §45.4, but §45.\n')
        self.assertEqual(self.seen(), [('UNKNOWN LESSON', 'a.md:1')])

    def test_opt_out_needs_a_reason(self):
        self.write('a.md', '§8 <!-- lesson-ok: a section of the skill -->\n'
                           '§8 <!-- lesson-ok: -->\n')
        self.assertEqual(self.seen(), [('UNKNOWN LESSON', 'a.md:2')])

    def test_exclude(self):
        self.write('vendor/x/a.md', '§9\n')
        self.assertEqual(self.seen({'exclude': ['vendor/**']}), [])
        self.assertEqual(len(self.seen({'exclude': ['other/**']})), 1)

    def test_files_that_are_not_read(self):
        self.write('real.md', '§9\n')
        (self.root / 'alias.md').symlink_to('real.md')
        (self.root / 'image.png').write_bytes(b'\xff\xa79 \xc2\xa79')
        self.assertEqual(self.seen(), [('UNKNOWN LESSON', 'real.md:1')])

    def test_an_untracked_file_is_not_read(self):
        self.assertEqual(self.seen(), [])
        self.write('later.md', '§9\n')
        cfg = self.cfg({'lessons': {'page': 'docs/lessons.md'}})
        self.assertEqual(lesson_refs.check_lesson_refs(self.root, cfg), [])

    def test_marker(self):
        self.write('docs/lessons.md', INDEX.replace('§', 'L-'))
        self.write('a.md', 'See L-2, L-9 and §9.\n')
        self.assertEqual(self.seen(marker='L-'), [('UNKNOWN LESSON', 'a.md:1')])

    def test_unconfigured_or_missing_page_reports_nothing(self):
        self.write('a.md', '§9\n')
        self.assertEqual(self.seen(page=''), [])
        self.assertEqual(self.seen(page='nope.md'), [])

    def test_the_table_shape_has_no_numbers(self):
        self.assertEqual(self.seen(shape='table'),
                         [('LESSONS SHAPE', 'docs/lessons.md')])


class HomesThatCite(LessonRefs):
    def setUp(self):
        super().setUp()
        self.write('.agents/skills/agent-scripts/SKILL.md', 'Test it.\n')
        self.write('scripts/check.sh', '# Read the status.\n')

    def test_off_by_default(self):
        self.assertEqual(self.seen(), [])

    def test_skills(self):
        self.assertEqual(self.seen({'home-cites': 'skills'}),
                         [('LESSON NOT CITED', 'docs/lessons.md:3')])
        self.write('.agents/skills/agent-scripts/SKILL.md', 'Test it (§1).\n')
        self.assertEqual(self.seen({'home-cites': 'skills'}), [])

    def test_all_reads_files_too(self):
        self.write('.agents/skills/agent-scripts/SKILL.md', 'Test it (§1).\n')
        self.assertEqual(self.seen({'home-cites': 'all'}),
                         [('LESSON NOT CITED', 'docs/lessons.md:4')])
        self.write('scripts/check.sh', '# Read the status (§2).\n')
        self.assertEqual(self.seen({'home-cites': 'all'}), [])

    def test_a_citation_in_the_extension_counts(self):
        self.write('.helen/ext/agent-scripts.md', 'Test it (§1).\n')
        self.assertEqual(len(self.seen({'home-cites': 'skills'})), 1)
        self.assertEqual(self.seen({'home-cites': 'skills',
                                    'extensions': '.helen/ext'}), [])

    def test_a_shared_skill_that_is_a_link(self):
        shared = self.write('.shared/agent-scripts/SKILL.md', 'It (§1).\n')
        for path in (self.root / '.agents/skills/agent-scripts').iterdir():
            path.unlink()
        (self.root / '.agents/skills/agent-scripts').rmdir()
        (self.root / '.agents/skills/agent-scripts').symlink_to(shared.parent)
        self.assertEqual(self.seen({'home-cites': 'skills'}), [])

    def test_unknown_value(self):
        self.assertEqual(self.seen({'home-cites': 'some'}),
                         [('LESSONS SHAPE', 'docs/lessons.md')])


if __name__ == '__main__':
    unittest.main()
