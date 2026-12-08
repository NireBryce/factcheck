"""The wiki's two reporting scripts, history_candidates.py and
wiki_churn.py: each is shown a case it exists to report, and one it must
leave out. Neither fails a run, so these tests are the only proof that
either can say anything at all."""

import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / 'wiki' / 'meta' / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import history_candidates  # noqa: E402
import wiki_churn  # noqa: E402

FINISHED = """# Page

_Last modified: 2026-12-01_

## Old layout (historical)

The old layout was retired on 2026-10-01 and superseded by the new one.

## How it works

The check reads each page and is still the case today.
"""


class HistoryCandidates(unittest.TestCase):
    def test_scores_a_finished_section_above_a_live_one(self):
        sections = {heading: history_candidates.score(heading, body)[0]
                    for heading, body, _ in history_candidates.sections(FINISHED)}
        self.assertGreater(sections['Old layout (historical)'], 0)
        self.assertEqual(sections['How it works'], 0)

    def run_script(self, root, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / 'history_candidates.py'),
             '--root', str(root), *args],
            capture_output=True, text=True, check=True).stdout

    def test_lists_the_section_and_skips_agent_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            wiki = pathlib.Path(tmp) / 'wiki'
            wiki.mkdir()
            (wiki / 'page.md').write_text(FINISHED)
            (wiki / 'page-for-agents.md').write_text(FINISHED)
            out = self.run_script(tmp)
        self.assertIn('wiki/page.md:5', out)
        self.assertIn('-> page-history.md (would be new)', out)
        self.assertNotIn('page-for-agents.md', out)

    def test_says_so_when_nothing_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            wiki = pathlib.Path(tmp) / 'wiki'
            wiki.mkdir()
            (wiki / 'page.md').write_text('# Page\n\n## Live\n\nIt works.\n')
            self.assertIn('no candidate sections', self.run_script(tmp))


class Churn(unittest.TestCase):
    def git(self, root, *args):
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull,
               'GIT_CONFIG_NOSYSTEM': '1'}
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t',
                        '-C', str(root), *args],
                       env=env, check=True, capture_output=True)

    def test_counts_commits_per_wiki_page_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            self.git(root, 'init', '-q')
            (root / 'wiki').mkdir()
            for number in range(3):
                (root / 'wiki' / 'busy.md').write_text(f'# Busy\n\n{number}\n')
                (root / 'other.md').write_text(f'{number}\n')
                self.git(root, 'add', '-A')
                self.git(root, 'commit', '-q', '-m', f'edit {number}')
            stats = wiki_churn.churn(root)
        self.assertEqual(stats['wiki/busy.md']['commits'], 3)
        self.assertNotIn('other.md', stats)


if __name__ == '__main__':
    unittest.main()
