"""restatement: shared 8-gram prose between docs as REVIEW findings;
what's excluded from matching, sibling pairs held back, exempt pairs,
the floor, and opt-in."""
from .helpers import Tree

from factcheck.checks import restatement

ON = {'restatement': {'enable': True}, 'scopes': {'docs': ['**/*.md']}}
FACT = ('the session start hook wires the git hooks path when it is unset '
        'and reports a different value without changing it')


class Restatement(Tree):
    def findings(self, data=ON):
        return restatement.check_restatement(self.root, self.cfg(data))

    def test_shared_prose_is_one_review_finding_per_pair(self):
        self.write('AGENTS.md', f'# A\n\nIntro words here. {FACT}.\n')
        self.write('docs/guide.md', f'# G\n\nElsewhere, {FACT}. Also more.\n')
        self.write('docs/other.md', '# O\n\nnothing in common at all here.\n')
        f = self.findings()
        # path:line at the longest span in one doc, the other's in the
        # message.
        self.assertEqual([(x.path, x.review) for x in f],
                         [('AGENTS.md:3', True)])
        self.assertIn('docs/guide.md:3', f[0].message)

    def test_text_inside_marked_blocks_is_not_matched(self):
        block = f'<!-- block:notice -->\n{FACT}.\n<!-- /block:notice -->\n'
        self.write('a.md', f'# A\n\n{block}\nOwn words for page a.\n')
        self.write('b.md', f'# B\n\n{block}\nDifferent prose in page b.\n')
        self.assertEqual(self.findings(), [])

    def test_same_text_outside_a_block_is_still_matched(self):
        block = f'<!-- block:notice -->\n{FACT}.\n<!-- /block:notice -->\n'
        self.write('a.md', f'# A\n\n{block}')
        self.write('b.md', f'# B\n\nCopied by hand: {FACT}.\n')
        self.write('c.md', f'# C\n\nAnd again: {FACT}.\n')
        found = self.findings()
        self.assertEqual([item.path for item in found], ['b.md:3'])
        self.assertIn('c.md:3', found[0].message)

    def test_text_inside_a_generated_region_is_not_matched(self):
        region = (f'<!-- generated:table -- from a source -->\n\n{FACT}.\n\n'
                  f'<!-- /generated -->\n')
        self.write('a.md', f'# A\n\n{region}\nOwn words for page a.\n')
        self.write('b.md', f'# B\n\nThe source says {FACT}.\n')
        self.assertEqual(self.findings(), [])

    def test_malformed_markers_leave_the_page_matched(self):
        self.write('a.md', f'# A\n\n<!-- block:notice -->\n{FACT}.\n')
        self.write('b.md', f'# B\n\n{FACT}.\n')
        self.assertEqual(len(self.findings()), 1)

    def test_under_the_floor_is_not_reported(self):
        short = 'one two three four five six seven eight nine'
        self.write('a.md', f'{short}\n')
        self.write('b.md', f'{short}\n')
        self.assertEqual(self.findings(), [])
        data = {**ON, 'restatement': {'enable': True, 'min-words': 9}}
        self.assertEqual(len(self.findings(data)), 1)

    def test_fences_titles_and_contents_do_not_count(self):
        body = (f'# {FACT}\n\n## Contents\n\n- {FACT}\n\n## Body\n\n'
                f'```sh\n{FACT}\n```\n')
        self.write('a.md', body)
        self.write('b.md', body)
        self.assertEqual(self.findings(), [])

    def test_sibling_pairs_held_back_unless_asked(self):
        self.write('docs/page.md', f'{FACT}\n')
        self.write('docs/page-for-agents.md', f'{FACT}\n')
        self.assertEqual(self.findings(), [])
        data = {**ON, 'restatement': {'enable': True, 'siblings': True}}
        self.assertEqual(len(self.findings(data)), 1)

    def test_exempt_pairs_either_order(self):
        self.write('docs/lessons.md', f'{FACT}\n')
        self.write('docs/lessons/1-x.md', f'{FACT}\n')
        data = {**ON, 'restatement': {
            'enable': True,
            'exempt-pairs': [['^docs/lessons/', r'^docs/lessons\.md$']]}}
        self.assertEqual(self.findings(data), [])
        self.assertEqual(len(self.findings()), 1)

    def test_repeated_boilerplate_is_bounded(self):
        # A sentence repeated inside every doc: one finding per pair, and
        # the shared total can't exceed what either doc has.
        for i in range(4):
            self.write(f'd{i}.md', (FACT + '. ') * 30 + '\n')
        f = self.findings()
        self.assertEqual(len(f), 6)
        doc_words = len(restatement.words_of((FACT + '. ') * 30))
        for x in f:
            words = int(x.message.split('~')[1].split()[0])
            self.assertLessEqual(words, doc_words)

    def test_malformed_exempt_pairs_is_a_config_finding(self):
        self.write('a.md', f'{FACT}\n')
        for bad in (['only-one'], [['a', 'b', 'c']], [['(', 'x']]):
            data = {**ON, 'restatement': {'enable': True,
                                          'exempt-pairs': bad}}
            self.assertEqual([x.tag for x in self.findings(data)],
                             ['BAD CONFIG'])

    def test_off_unless_enabled(self):
        self.write('a.md', f'{FACT}\n')
        self.write('b.md', f'{FACT}\n')
        self.assertEqual(self.findings({'scopes': ON['scopes']}), [])
