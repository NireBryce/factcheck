"""history: lesson numbers that left the lessons index but are still
cited.

Opt-in (`[history] enable`) and REVIEW only. It reports a doc that cites
a lesson number (`§14`) after that number was removed from the lessons
index. `lessons-index` checks the index page and its articles but not who
cites them, and only git history shows that a number used to exist.

The check reads the page named by `[lessons] page`, the setting
`lessons-index` uses, and recognises the index's two number shapes: the
`**§N**` entry marker and the `## N.` section heading. `[lessons] marker`
replaces the `§`, in entries and in citations. The check reads the page's
history with one `git log -p --follow`. A number is a ghost when a commit
deleted it from the page and no later commit added it back. A ghost is a
finding only where today's docs still cite it. The check needs git and
raises NotAGitCheckout without it, like the other checks that read git.

The check does not read numbers without their own marker, such as the 5 in
`§§2, 5`, or any other way of citing a lesson. A repo that uses another
form can check it with a plugin.
"""
import re
import subprocess

from .. import gitfiles
from ..findings import Finding, at_line
from ..registry import check
from ..textfile import read_text, split_lines

SECTION_NUM = re.compile(r'^#{1,6}\s+(\d+)\.\s', re.M)
DEFAULT_MARKER = '§'


def cited_rx(marker):
    """A regex for a citation, with the number as group 1. A space is
    allowed after `§` only, because `# 2` is a heading and not a citation
    of `#2`. A marker that starts with a letter does not match inside a
    word, so `L2` is not cited by `HTML2`."""
    space = r'\s*' if marker == DEFAULT_MARKER else ''
    start = r'(?<!\w)' if marker[0].isalnum() else ''
    return re.compile(start + re.escape(marker) + space + r'(\d+)')


def page_numbers(text, marker=DEFAULT_MARKER):
    """Every lesson number the page states, in either shape."""
    entry = re.compile(r'\*\*' + re.escape(marker) + r'(\d+)\*\*')
    return ({int(number) for number in entry.findall(text)}
            | {int(number) for number in SECTION_NUM.findall(text)})


def removed_numbers(root, page_rel, marker=DEFAULT_MARKER):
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
    for line in split_lines(result.stdout):
        if line.startswith('\x02'):
            if sha is not None:
                commits.append((sha, removed, added))
            sha, removed, added = line[1:8], set(), set()
        elif line.startswith('-') and not line.startswith('---'):
            removed |= page_numbers(line, marker)
        elif line.startswith('+') and not line.startswith('+++'):
            added |= page_numbers(line, marker)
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
       reads={'history': ('enable',), 'lessons': ('page', 'marker')})
def check_history(root, cfg):
    """Reports each citation in today's docs of a lesson number that a
    commit removed from the lessons index. Off unless `[history] enable` is
    set."""
    if not cfg.section('history').get('enable'):
        return []
    lessons = cfg.section('lessons')
    page_rel = lessons.get('page')
    marker = lessons.get('marker', DEFAULT_MARKER)
    if not page_rel:
        return []
    if not (root / page_rel).is_file():
        return [Finding('MISSING LESSONS PAGE', page_rel,
                        '[lessons] page names no file')]
    if not marker:
        return [Finding('LESSONS MARKER', page_rel,
                        '[lessons] marker is empty, so `history` cannot '
                        'tell a citation from any other number')]
    # Raises NotAGitCheckout when git is not installed, which the `git log`
    # in removed_numbers does not.
    gitfiles.tracked_files(root)
    head = page_numbers(read_text(root / page_rel), marker)
    ghosts = {number: sha for number, sha
              in removed_numbers(root, page_rel, marker).items()
              if number not in head}
    cited = cited_rx(marker)
    findings = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        if rel == page_rel:
            continue  # the index defines the numbers; it does not cite them
        text = read_text(path)
        for match in cited.finditer(text):
            number = int(match.group(1))
            if number in ghosts:
                findings.append(Finding(
                    'GHOST LESSON', at_line(path, text, match.start()),
                    f"cites {marker}{number}, which left the lessons index in "
                    f"{ghosts[number]} -- restore the lesson or fix the "
                    f"citation", review=True))
    return findings
