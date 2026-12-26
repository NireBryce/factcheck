"""lessons-index: entries, articles, numbering gaps and required fields,
on fixture pages.

Two entries are copied from the index of nixos-configs, which the check was
generalized from."""
import subprocess
import unittest

from .helpers import Tree

from factcheck.bundled import lessons

CFG = {'lessons': {'page': 'docs/lessons.md'}}
# Two entries copied from nixos-configs' index, so the entry pattern is
# tested on real input.
REAL_1 = ('- **§1** [A tool that reports success has not been tested]'
          '(lessons/1-success-is-not-tested.md) — test a checker against '
          'a case it should catch, in the same commit; prefer shapes that '
          'cannot lose evidence. Home: AGENTS.md "Before calling it done"; '
          'skill `agent-scripts`. Enforced: none (reminded by the '
          'lesson-reminder hook on creating a script).')
REAL_2 = ('- **§2** [When a tool contradicts you, suspect yourself first]'
          '(lessons/2-suspect-yourself-first.md) — check your own '
          'assumption (which commit, which shell semantics) before calling '
          'a tool broken. Home: AGENTS.md "Before calling it done". '
          'Enforced: none.')


class Index(Tree):
    def setUp(self):
        super().setUp()
        self.write('docs/lessons/1-success-is-not-tested.md',
                   '# 1. A tool that reports success has not been tested\n')
        self.write('docs/lessons/2-suspect-yourself-first.md',
                   '# 2. When a tool contradicts you, suspect yourself first\n')

    def tags(self, page, data=CFG):
        self.write('docs/lessons.md', page)
        return sorted(finding.tag for finding in
                      lessons.check_lessons_index(self.root, self.cfg(data)))


class LessonsIndex(Index):
    def test_real_entries_are_clean(self):
        self.assertEqual(self.tags(f'# Lessons\n\n{REAL_1}\n{REAL_2}\n'), [])

    def test_symlinked_article_is_not_an_article(self):
        (self.root / 'docs/lessons/3-alias.md').symlink_to(
            '1-success-is-not-tested.md')
        self.assertEqual(self.tags(f'# Lessons\n\n{REAL_1}\n{REAL_2}\n'), [])

    def test_unconfigured_is_vacuous(self):
        self.write('docs/lessons.md', 'anything\n')
        self.assertEqual(lessons.check_lessons_index(self.root, self.cfg()),
                         [])

    def test_configured_page_missing(self):
        self.assertEqual(
            [finding.tag for finding in lessons.check_lessons_index(
                self.root, self.cfg({'lessons': {'page': 'nope.md'}}))],
            ['MISSING LESSONS PAGE'])

    def test_gap_missing_field_and_article(self):
        page = f'{REAL_1}\n' + REAL_2.replace(' Enforced: none.', '') + \
            '\n- **§4** [T](lessons/4-t.md) — r. Home: x. Enforced: y.\n'
        self.assertEqual(self.tags(page), [
            'LESSON FIELD', 'MISSING ARTICLE', 'MISSING ARTICLE',
            'MISSING LESSON'])

    def test_wrong_link_duplicate_and_malformed(self):
        page = (f'{REAL_1}\n{REAL_2}\n'
                + REAL_2.replace('2-suspect', '1-success') + '\n'
                + '- **§9 no brackets\n')
        self.assertEqual(self.tags(page), [
            'DUPLICATE LESSON', 'LESSON LINK', 'MALFORMED LESSON'])

    def test_article_name_and_title(self):
        self.write('docs/lessons/Notes.md', 'x\n')
        self.write('docs/lessons/2-suspect-yourself-first.md', '# Two\n')
        self.write('docs/lessons/0-human-README.md', '# about\n')
        data = {'lessons': {'page': 'docs/lessons.md',
                            'exempt': ['0-human-README.md']}}
        self.assertEqual(self.tags(f'{REAL_1}\n{REAL_2}\n', data), [
            'LESSON ARTICLE NAME', 'LESSON ARTICLE TITLE'])

    def test_no_exempt_by_default(self):
        # No file is exempt by default, so without configuration every file
        # in the directory must be named like a lesson (#20).
        self.write('docs/lessons/0-human-README.md', '# about\n')
        self.assertEqual(self.tags(f'{REAL_1}\n{REAL_2}\n'),
                         ['LESSON ARTICLE NAME'])

    def test_double_dash_separator_and_custom_fields(self):
        page = '- **#1** [T](lessons/1-success-is-not-tested.md) -- r. Why: x.\n'
        data = {'lessons': {'page': 'docs/lessons.md', 'marker': '#',
                            'fields': ['Why']}}
        self.write('docs/lessons/2-suspect-yourself-first.md', '# 2. x\n')
        self.assertEqual(self.tags(page, data), ['MISSING LESSON'])


class LessonsLayouts(Tree):
    """The page and the article directory in different places relative to
    each other, and the remaining findings."""

    def run_check(self, data):
        return sorted(finding.tag for finding in
                      lessons.check_lessons_index(self.root, self.cfg(data)))

    def entry(self, link, number=1):
        return f'- **§{number}** [T]({link}) — r. Home: x. Enforced: y.\n'

    def test_article_dir_outside_the_page_dir(self):
        self.write('wiki/arts/1-a.md', '# 1. A\n')
        data = {'lessons': {'page': 'docs/l.md', 'dir': 'wiki/arts'}}
        self.write('docs/l.md', self.entry('../wiki/arts/1-a.md'))
        self.assertEqual(self.run_check(data), [])
        # Resolves to docs/wiki/arts/1-a.md, which is not the article.
        self.write('docs/l.md', self.entry('wiki/arts/1-a.md'))
        self.assertEqual(self.run_check(data), ['LESSON LINK'])

    def test_root_level_page_and_sibling_prefixed_dir(self):
        self.write('L/1-a.md', '# 1. A\n')
        self.write('L.md', self.entry('./L/1-a.md'))
        self.assertEqual(self.run_check({'lessons': {'page': 'L.md'}}), [])
        self.write('wikifoo/x/1-a.md', '# 1. A\n')
        self.write('wiki/l.md', self.entry('../wikifoo/x/1-a.md'))
        self.assertEqual(self.run_check(
            {'lessons': {'page': 'wiki/l.md', 'dir': 'wikifoo/x/'}}), [])

    def test_duplicate_article_and_configured_exempt(self):
        self.write('docs/l/1-a.md', '# 1. A\n')
        self.write('docs/l/1-b.md', '# 1. B\n')
        self.write('docs/l/NOTES.md', 'x\n')
        self.write('docs/l.md', self.entry('l/1-a.md'))
        data = {'lessons': {'page': 'docs/l.md', 'exempt': ['NOTES.md']}}
        self.assertEqual(self.run_check(data), ['DUPLICATE ARTICLE'])

    def test_page_inside_its_own_article_dir_is_not_an_article(self):
        self.write('docs/1-a.md', '# 1. A\n')
        self.write('docs/l.md', self.entry('1-a.md'))
        self.assertEqual(self.run_check(
            {'lessons': {'page': 'docs/l.md', 'dir': 'docs'}}), [])

    def test_field_name_must_be_whole(self):
        self.write('docs/l/1-a.md', '# 1. A\n')
        self.write('docs/l.md', '- **§1** [T](l/1-a.md) — r. NotHome: x. '
                   'Enforced: y.\n')
        self.assertEqual(self.run_check({'lessons': {'page': 'docs/l.md'}}),
                         ['LESSON FIELD'])



class LineNumbers(Tree):
    def test_a_finding_about_an_entry_names_its_line(self):
        self.write('docs/lessons/1-first.md', '# 1. First\n')
        entry = '- **§1** [First](lessons/1-first.md) — a rule. Home: x.\n'
        self.write('docs/lessons.md',
                   f'# Lessons\n\n{entry}- **§2** broken\n{entry}')
        self.assertEqual(
            [(finding.tag, finding.path) for finding in
             lessons.check_lessons_index(self.root, self.cfg(CFG))],
            [('LESSON FIELD', 'docs/lessons.md:3'),
             ('MALFORMED LESSON', 'docs/lessons.md:4'),
             ('DUPLICATE LESSON', 'docs/lessons.md:5'),
             ('LESSON FIELD', 'docs/lessons.md:5')])


SHORT = ('- **§3** Pipes hide a failure — read the exit status of the first '
         'command. Home: `docs/deploy.md`. Enforced: none.')


class OptionalArticles(Index):
    """`[lessons] articles = "optional"`: a short lesson has no article."""

    def optional(self, page, **more):
        return self.tags(page, {'lessons': {
            'page': 'docs/lessons.md', 'articles': 'optional', **more}})

    def test_a_title_without_a_link_needs_the_setting(self):
        page = f'{REAL_1}\n{REAL_2}\n{SHORT}\n'
        self.assertEqual(self.optional(page), [])
        self.assertEqual(self.tags(page), ['MALFORMED LESSON'])

    def test_a_linked_article_still_has_to_exist(self):
        linked = SHORT.replace('Pipes hide a failure',
                               '[Pipes hide a failure](lessons/3-pipes.md)')
        self.assertEqual(self.optional(f'{REAL_1}\n{REAL_2}\n{linked}\n'),
                         ['MISSING ARTICLE'])

    def test_an_article_that_its_entry_does_not_link(self):
        self.write('docs/lessons/3-pipes.md', '# 3. Pipes hide a failure\n')
        self.assertEqual(self.optional(f'{REAL_1}\n{REAL_2}\n{SHORT}\n'),
                         ['LESSON LINK'])

    def test_gaps_fields_and_duplicates_are_still_reported(self):
        page = (f"{REAL_1}\n{REAL_2}\n{SHORT.replace('§3', '§4')}\n"
                f"{SHORT.replace('§3', '§4').replace(' Enforced: none.', '')}")
        self.assertEqual(self.optional(page), [
            'DUPLICATE LESSON', 'LESSON FIELD', 'MISSING LESSON'])

    def test_unknown_value(self):
        self.assertEqual(self.optional(REAL_1, articles='maybe'),
                         ['LESSONS SHAPE'])


class IndexHomes(Index):
    """`[lessons] check-home = true`: what an entry's Home names."""

    def homes(self, home, **more):
        self.git_add()
        line = SHORT.replace('`docs/deploy.md`', home)
        return self.tags(f'{REAL_1}\n{REAL_2}\n{line}\n', {'lessons': {
            'page': 'docs/lessons.md', 'articles': 'optional',
            'check-home': True, **more}})

    def git_add(self):
        self.write('.agents/skills/agent-scripts/SKILL.md',
                   'Test a checker against a case it should catch.\n')
        self.write('docs/deploy.md', 'Read the exit status of each command.\n')
        self.write('docs/other.md', 'Nothing here.\n')
        for args in (['init', '-q'], ['add', '-A']):
            subprocess.run(['git', '-C', str(self.root), *args], check=True)

    def test_a_home_that_exists_and_states_the_rule(self):
        self.assertEqual(self.homes('`docs/deploy.md`'), [])

    def test_a_missing_file_and_skill(self):
        self.assertEqual(self.homes('`docs/gone.md`; skill `nope`'),
                         ['UNKNOWN HOME', 'UNKNOWN HOME'])
        self.assertEqual(self.homes('`docs/gone.md`', **{'check-home': False}),
                         [])

    def test_an_empty_home(self):
        self.assertEqual(self.homes(''), ['EMPTY HOME'])

    def test_a_home_that_never_states_the_rule_is_a_review(self):
        self.assertEqual(self.homes('`docs/other.md`'), ['THIN HOME'])

    def test_the_words_of_another_field_are_not_the_rule(self):
        # `docs/other.md` holds the words of `Seen:`, and not the rule.
        self.write('docs/seen.md', 'deployment succeeded partially\n')
        self.assertEqual(self.homes(
            '`docs/seen.md`', fields=['Seen', 'Home', 'Enforced']),
            ['LESSON FIELD'] * 3 + ['THIN HOME'])
        entry = SHORT.replace('command. ', 'command. Seen: a deployment '
                              'succeeded partially. ')
        self.assertEqual(self.tags(entry.replace('§3', '§1').replace(
            'deploy.md', 'seen.md'), {'lessons': {
                'page': 'docs/lessons.md', 'articles': 'optional',
                'check-home': True, 'dir': 'docs/none',
                'fields': ['Seen', 'Home', 'Enforced']}}), ['THIN HOME'])

    def test_field_of_ends_at_the_next_field(self):
        self.assertEqual(lessons.field_of(
            REAL_1, 'Home', ['Home', 'Enforced']),
            'AGENTS.md "Before calling it done"; skill `agent-scripts`')
        self.assertEqual(lessons.field_of(
            REAL_1, 'Enforced', ['Home', 'Enforced']),
            'none (reminded by the lesson-reminder hook on creating a '
            'script)')
        self.assertIsNone(lessons.field_of(REAL_1, 'Owner', ['Home']))


if __name__ == '__main__':
    unittest.main()
