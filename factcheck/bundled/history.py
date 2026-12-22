"""history: lesson numbers that left the lessons index but are still
cited.

Opt-in (`[history] enable`) and REVIEW only. It reports a doc that cites
a lesson number (`§14`) after that number was removed from the lessons
index. `lessons-index` checks the index page and its articles but not who
cites them, and only git history shows that a number used to exist.

The check reads the page named by `[lessons] page`, the setting
`lessons-index` uses, and recognises the index's two number shapes: the
`**§N**` entry marker and the `## N.` section heading. It reads the page's
history with one `git log -p --follow`. A number is a ghost when a commit
deleted it from the page and no later commit added it back. A ghost is a
finding only where today's docs still cite it. The check needs git and
raises NotAGitCheckout without it, like the other checks that read git.

The check does not read numbers without their own `§`, such as the 5 in
`§§2, 5`, or any other way of citing a lesson. A repo that uses another
form can check it with a plugin.
"""
import re
import subprocess

from .. import gitfiles
from ..findings import Finding
from ..registry import check
from ..textfile import read_text

ENTRY_NUM = re.compile(r'\*\*§(\d+)\*\*')
SECTION_NUM = re.compile(r'^#{1,6}\s+(\d+)\.\s', re.M)
CITED = re.compile(r'§\s*(\d+)')


def page_numbers(text):
    """Every lesson number the page states, in either shape."""
    return ({int(number) for number in ENTRY_NUM.findall(text)}
            | {int(number) for number in SECTION_NUM.findall(text)})


def removed_numbers(root, page_rel):
    """{number: short sha} of numbers whose last history event was a
    removal, from one `git log -p --follow` walk replayed oldest first.
    Within a commit the deletions apply before the additions, so a number
    that moves from an entry to a section in one commit does not count as
    removed."""
    result = subprocess.run(
        ['git', '-C', str(root), 'log', '--follow', '-p',
         '--format=\x02%H', '--', page_rel],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise gitfiles.NotAGitCheckout(f'{root} is not inside a git checkout')
    commits = []
    sha, removed, added = None, set(), set()
    for line in result.stdout.splitlines():
        if line.startswith('\x02'):
            if sha is not None:
                commits.append((sha, removed, added))
            sha, removed, added = line[1:8], set(), set()
        elif line.startswith('-') and not line.startswith('---'):
            removed |= page_numbers(line)
        elif line.startswith('+') and not line.startswith('+++'):
            added |= page_numbers(line)
    if sha is not None:
        commits.append((sha, removed, added))

    present, ghosts = set(), {}
    for csha, c_removed, c_added in reversed(commits):
        for number in c_removed:
            if number in present:
                ghosts[number] = csha
            present.discard(number)
        present |= c_added
    return {number: short_sha for number, short_sha in ghosts.items()
            if number not in present}


@check('history', order=180,
       reads={'history': ('enable',), 'lessons': ('page',)})
def check_history(root, cfg):
    """Reports each citation in today's docs of a lesson number that a
    commit removed from the lessons index. Off unless `[history] enable` is
    set."""
    if not cfg.section('history').get('enable'):
        return []
    page_rel = cfg.section('lessons').get('page')
    if not page_rel:
        return []
    tracked = set(gitfiles.tracked_files(root))
    head = page_numbers(read_text(root / page_rel))
    ghosts = {number: sha for number, sha
              in removed_numbers(root, page_rel).items()
              if number not in head}
    findings = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        if rel == page_rel:
            continue  # the index defines the numbers; it does not cite them
        for match in CITED.finditer(read_text(path)):
            number = int(match.group(1))
            if number in ghosts:
                findings.append(Finding(
                    'GHOST LESSON', str(path),
                    f"cites §{number}, which left the lessons index in "
                    f"{ghosts[number]} -- restore the lesson or fix the "
                    f"citation", review=True))
    return findings
