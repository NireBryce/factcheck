"""restatement: shared 8-gram prose between docs as REVIEW findings;
text left out of the comparison, sibling and exempt pairs, the minimum word
count, and the `enable` setting."""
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
        findings = self.findings()
        # path:line at the longest span in one doc, the other's in the
        # message.
        self.assertEqual([(finding.path, finding.review)
                          for finding in findings],
                         [('AGENTS.md:3', True)])
        self.assertIn('docs/guide.md:3', findings[0].message)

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

    def test_shared_words_are_counted_once(self):
        # From AGENTS.md and README.md: the README states the tail of the
        # sentence earlier too, so the 8-word windows of the shared
        # sentence don't line up on its side and form one span each.
        # The total is the words the two docs share, not the sum of the
        # windows.
        rule = ('A check that enforces one way of keeping docs, rather '
                'than a fact every repository shares, ')
        self.write('AGENTS.md', f'# A\n\n{rule}goes in bundled.\n')
        self.write('README.md', (
            '# R\n\nEach one enforces a particular way of keeping docs '
            'rather than a fact every repository shares.\n\n'
            f'{rule}is a bundled plugin instead.\n'))
        found = self.findings()
        self.assertEqual(len(found), 1)
        self.assertIn('~16 words shared', found[0].message)

    def test_repeated_boilerplate_is_bounded(self):
        # A sentence repeated inside every doc: one finding per pair, and
        # the shared total can't exceed what either doc has.
        for number in range(4):
            self.write(f'd{number}.md', (FACT + '. ') * 30 + '\n')
        findings = self.findings()
        self.assertEqual(len(findings), 6)
        doc_words = len(restatement.words_of((FACT + '. ') * 30))
        for finding in findings:
            words = int(finding.message.split('~')[1].split()[0])
            self.assertLessEqual(words, doc_words)

    def test_malformed_exempt_pairs_is_a_config_finding(self):
        self.write('a.md', f'{FACT}\n')
        for bad in (['only-one'], [['a', 'b', 'c']], [['(', 'x']]):
            data = {**ON, 'restatement': {'enable': True,
                                          'exempt-pairs': bad}}
            self.assertEqual([finding.tag for finding in self.findings(data)],
                             ['BAD CONFIG'])

    def test_off_unless_enabled(self):
        self.write('a.md', f'{FACT}\n')
        self.write('b.md', f'{FACT}\n')
        self.assertEqual(self.findings({'scopes': ON['scopes']}), [])


# The plugin from book/src/walkthrough.md, which a wiki guide once copied
# whole.
PLUGIN = '''```python
from factcheck.findings import Finding
from factcheck.registry import check
from factcheck.textfile import read_text


@check('todo')
def check_todo(root, cfg):
    findings = []
    for path in cfg.scope('docs'):
        for number, line in enumerate(read_text(path).splitlines(), 1):
            if 'TODO' in line:
                findings.append(Finding('TODO', f'{path}:{number}',
                                        'an unfinished sentence was committed'))
    return findings
```
'''


class RestatementCode(Tree):
    def findings(self, data=ON):
        return restatement.check_restatement(self.root, self.cfg(data))

    def test_copied_fence_is_reported(self):
        self.write('book/walkthrough.md', f'# W\n\nWrite this:\n\n{PLUGIN}')
        self.write('wiki/plugin.md', f'# P\n\nA plugin:\n\n{PLUGIN}')
        found = self.findings()
        self.assertEqual([(item.path, item.review) for item in found],
                         [('book/walkthrough.md:6', True)])
        self.assertIn('12 of 12 lines match the fence at wiki/plugin.md:6',
                      found[0].message)

    def test_indentation_and_blank_lines_do_not_hide_a_copy(self):
        lines = PLUGIN.splitlines()
        reindented = '\n'.join(['```python'] + ['  ' + line
                               for line in lines[1:-1] if line.strip()]
                               + ['```']) + '\n'
        self.write('a.md', f'# A\n\n{PLUGIN}')
        self.write('b.md', f'# B\n\n{reindented}')
        self.assertEqual(len(self.findings()), 1)

    def test_repeated_short_command_is_not_reported(self):
        fence = '```sh\nscripts/check\npython3 -m factcheck check\n```\n'
        for name in ('a.md', 'b.md', 'c.md'):
            self.write(name, f'# T\n\n{fence}')
        self.assertEqual(self.findings(), [])

    def test_mostly_copied_short_fence_is_reported_by_ratio(self):
        # 6 of 7 lines match: under code-min-lines (10), over 80% of the
        # shorter fence and over half of code-min-lines.
        body = [f'step {number}' for number in range(7)]
        changed = body[:3] + ['step three, renamed'] + body[4:]
        self.write('a.md', '# A\n\n```\n' + '\n'.join(body) + '\n```\n')
        self.write('b.md', '# B\n\n```\n' + '\n'.join(changed) + '\n```\n')
        found = self.findings()
        self.assertEqual(len(found), 1)
        self.assertIn('6 of 7 lines', found[0].message)

    def test_fences_in_one_doc_are_not_paired(self):
        self.write('a.md', f'# A\n\n{PLUGIN}\nAgain:\n\n{PLUGIN}')
        self.assertEqual(self.findings(), [])

    def test_fence_inside_a_marked_block_is_not_matched(self):
        block = f'<!-- block:plugin -->\n{PLUGIN}<!-- /block:plugin -->\n'
        self.write('a.md', f'# A\n\n{block}')
        self.write('b.md', f'# B\n\n{PLUGIN}')
        self.assertEqual(self.findings(), [])

    def test_code_off_and_exempt_pairs_hold_it_back(self):
        self.write('a.md', f'# A\n\n{PLUGIN}')
        self.write('b.md', f'# B\n\n{PLUGIN}')
        off = {**ON, 'restatement': {'enable': True, 'code': False}}
        self.assertEqual(self.findings(off), [])
        exempt = {**ON, 'restatement': {'enable': True,
                                        'exempt-pairs': [['^a', '^b']]}}
        self.assertEqual(self.findings(exempt), [])

    def test_symlinked_doc_is_not_paired_with_its_target(self):
        # wiki/<topic>/README.md is a symlink to 00-INDEX.md; scopes skip
        # symlinks, so a page is never reported against itself.
        self.write('wiki/00-INDEX.md', f'# I\n\n{FACT}.\n\n{PLUGIN}')
        (self.root / 'wiki' / 'README.md').symlink_to('00-INDEX.md')
        self.assertEqual(self.findings(), [])


# The two sections below are copied from README.md ("Findings") and
# book/src/how-it-works.md ("Findings and exit statuses"), which say the
# same thing in different words. The other two are unrelated sections
# from the same docs, so word weights have something to compare against.
README_FINDINGS = '''## Findings

Each finding prints as one line: `TAG  path: message`. Files are named
relative to the repository root, in the path and in the message, so the
same finding prints the same line in every checkout. A finding from a
heuristic that cannot be sure is tagged `REVIEW` and never fails a run
by itself; the output says when REVIEW findings were present, so they
are not missed. Every other finding is a hard finding and makes the run
exit with status 1.

Exit status 2 means factcheck could not run properly. The causes are a
usage error (an unknown flag or command, a flag missing its value, or a
root that is not a directory), a config file that cannot be used (a
`--config` path that names no file, text that is not valid TOML, or a
`[plugins] load` entry that is not a file), a check that reads
git-tracked files being run outside a git checkout, a file a check
reads that is not UTF-8 text, or a plugin check returning something
other than `Finding` objects.
'''
BOOK_FINDINGS = '''## Findings and exit statuses

A finding is one line: a tag in capitals, the file that makes the claim,
and a message. A finding is one of two kinds:

- A **hard finding** is a claim factcheck is confident is wrong, such as
  a link to a file that does not exist. Any hard finding makes the run
  exit with status 1.
- A **REVIEW finding** comes from a heuristic that cannot be sure, such
  as a backticked name that might be a file a build creates. It starts
  with `REVIEW` and never fails a run by itself. When a run has only
  REVIEW findings, the last line of output says so.

Exit status 0 means no hard findings. Status 1 means at least one hard
finding. Status 2 means factcheck could not run as asked: an unknown
command or flag, a config file that is not valid TOML, a plugin path that
names no file, or a file a check reads that is not UTF-8 text.
'''
PIN = '''## Using factcheck in a repository

Pin factcheck to one commit, so a change merged here reaches your
repository only when you move the pin. With nix, add it as a flake
input; `flake.lock` records the commit, and `nix flake update factcheck`
moves it. Without nix, name the commit in the install URL, and move the
pin by editing that URL when a newer factcheck release has what you need.
'''
WORKTREE = '''## Why

Several sessions can work in the same repository at once. If they share
one checkout, each sees the others' checkouts, commits and branch
deletions while its own task is in progress: files change back, the
current branch changes, and branch moves fail because the branch is
checked out in another session's directory.
'''
PARAPHRASE = {**ON, 'restatement': {'enable': True, 'paraphrase': True}}


class RestatementParaphrase(Tree):
    def findings(self, data=PARAPHRASE):
        return restatement.check_restatement(self.root, self.cfg(data))

    def write_docs(self):
        self.write('README.md', f'# R\n\n{README_FINDINGS}\n{PIN}')
        self.write('book/how-it-works.md', f'# H\n\n{BOOK_FINDINGS}')
        self.write('skills/worktree.md', f'# W\n\n{WORKTREE}')

    def test_retold_section_is_reported(self):
        self.write_docs()
        found = self.findings()
        self.assertEqual([(item.path, item.review) for item in found],
                         [('README.md:3', True)])
        self.assertIn('“Findings and exit statuses” at '
                      'book/how-it-works.md:3', found[0].message)

    def test_off_by_default(self):
        self.write_docs()
        self.assertEqual(self.findings(ON), [])

    def test_threshold_is_configurable(self):
        self.write_docs()
        strict = {**ON, 'restatement': {'enable': True, 'paraphrase': True,
                                        'paraphrase-min': 0.99}}
        self.assertEqual(self.findings(strict), [])

    def test_short_sections_are_left_out(self):
        self.write('a.md', '# A\n\n## One\n\nFindings exit status hard.\n')
        self.write('b.md', '# B\n\n## Two\n\nFindings exit status hard.\n')
        self.write('c.md', f'# C\n\n{WORKTREE}')
        self.assertEqual(self.findings(), [])
