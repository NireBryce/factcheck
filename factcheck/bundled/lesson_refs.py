"""lesson-refs: every lesson number that a file cites is on the lessons
index. A bundled plugin, off unless `[plugins] bundled` lists `lesson-refs`.

A repository that numbers its lessons cites them as `§12`, in docs, skills,
comments and config. A mistyped number still looks like a citation, and a
reader who follows it finds nothing, or a lesson about something else. This
check reads every file that git tracks and reports each cited number that
`[lessons] page` has no entry for:

    UNKNOWN LESSON  docs/deploy.md:12: §61 is cited, and docs/lessons.md
    has no such lesson

A citation is the marker and a number (`§12`), or the marker twice and
several numbers (`§§3, 7 and 12`, `§§1-4`). A number with a decimal part
(`§4.1`) is a section of another document, and is not read as a lesson. The
check cannot see that `§8` means section 8 of another file when a lesson 8
exists. When there is no lesson 8, it reports the line; end that line with
`lesson-ok: <reason>`, in a comment.

With `home-cites`, the check also looks the other way. A Home is the file
that holds a lesson's rule. When it cites the lesson, a reader can find out
why the rule exists, and somebody who deletes the rule sees that a lesson
needs it:

    LESSON NOT CITED  docs/lessons.md:9: skill `deploy` is the Home of §12
    and does not cite it

The check reads `[lessons]` for the page and the form of its entries, and
needs the index shape of `lessons-index`, because the rows of a table have
no numbers. `history` is a different check: it reports numbers that the
index once had. Both need git.

Config (`[lesson-refs]`), every key optional:

    [lesson-refs]
    exclude = ["vendor/**"]          # globs of files not to read
    home-cites = "skills"            # or "all", for skills and files;
                                     # default: "none"
    extensions = "docs/skills"       # a directory of <skill>.md files that
                                     # add to a skill; a citation there
                                     # counts for the skill

`home-cites` was generalized from nixos-configs'
tools/docchecks/skill_lessons.py.
"""
import re

from ..checks.paths import (DEFAULT_EXTS, all_suffixes, mention_rx,
                            normalize, resolves)
from ..checks.skills import SKILL_MENTION, skill_dirs
from ..config import without_symlinks
from ..findings import Finding
from ..gitfiles import tracked_files
from ..globs import glob_regex
from ..registry import check
from ..textfile import NotText, read_text, split_lines
from .lessons import field_of, index_entries

LESSON_OK = re.compile(r'lesson-ok:\s*(?!-->|\*/)\S')
SEE = ('a cited lesson that the index lacks: correct the number, or end the '
       'line with `lesson-ok: <reason>` when it is no lesson')
CITE_SEE = ("a Home that does not cite its lesson: write the lesson's number "
            'beside the rule')
HOME_PATH = mention_rx(DEFAULT_EXTS)
HOME_CITES = ('none', 'skills', 'all')


class Citations:
    """Finds the lesson numbers that a text cites with one marker."""

    def __init__(self, marker):
        one = re.escape(marker)
        number = r'\d+(?![\d]|\.\d)'
        self.several = re.compile(
            rf'{one}{one}\s*({number}(?:\s*(?:,|and|&|-|–)\s*(?:and\s+)?'
            rf'(?:{one})?{number})*)')
        self.single = re.compile(rf'(?<!{one}){one}\s?({number})')

    def in_line(self, line):
        """The numbers that one line cites, in the order found."""
        found = []
        for match in self.several.finditer(line):
            found += [int(number)
                      for number in re.findall(r'\d+', match.group(1))]
        rest = self.several.sub(' ', line)
        return found + [int(match.group(1))
                        for match in self.single.finditer(rest)]

    def in_text(self, text):
        return {number for line in split_lines(text)
                for number in self.in_line(line)}


@check('lesson-refs', order=155,
       reads={'lesson-refs': ('exclude', 'home-cites', 'extensions'),
              'lessons': ('page', 'marker', 'fields', 'home-column',
                          'shape')})
def check_lesson_refs(root, cfg):
    lessons = cfg.section('lessons')
    settings = cfg.section('lesson-refs')
    page_rel = lessons.get('page')
    if not page_rel or not (root / page_rel).is_file():
        return []       # `lessons-index` reports a page that is missing
    if lessons.get('shape', 'index') != 'index':
        return [Finding('LESSONS SHAPE', page_rel,
                        'lesson-refs needs [lessons] shape = "index": the '
                        'rows of a table have no numbers')]
    home_cites = settings.get('home-cites', 'none')
    if home_cites not in HOME_CITES:
        return [Finding('LESSONS SHAPE', page_rel,
                        f'[lesson-refs] home-cites is "{home_cites}", not '
                        + ' or '.join(f'"{word}"' for word in HOME_CITES))]
    marker = lessons.get('marker', '§')
    citations = Citations(marker)
    entries = index_entries(read_text(root / page_rel), marker)
    known = {number for _, number, _ in entries}
    tracked = tracked_files(root)
    findings = _unknown(root, page_rel, marker, citations, known, tracked,
                        settings.get('exclude', ()))
    if home_cites != 'none':
        findings += _not_cited(root, cfg, page_rel, marker, citations, entries,
                               set(tracked), home_cites == 'all')
    return findings


def _unknown(root, page_rel, marker, citations, known, tracked, exclude):
    """A finding for each cited number that is not in `known`."""
    left_out = [glob_regex(pattern) for pattern in exclude]
    findings = []
    for rel in tracked:
        path = root / rel
        if path.is_symlink() or not path.is_file() \
                or any(pattern.match(rel) for pattern in left_out):
            continue
        try:
            lines = split_lines(read_text(path))
        except NotText:
            continue    # an image, or a file in another encoding
        for line_number, line in enumerate(lines, 1):
            if marker not in line or LESSON_OK.search(line):
                continue
            findings += [
                Finding('UNKNOWN LESSON', f'{rel}:{line_number}',
                        f'{marker}{number} is cited, and {page_rel} has no '
                        'such lesson', see=SEE)
                for number in dict.fromkeys(citations.in_line(line))
                if number not in known]
    return findings


def _not_cited(root, cfg, page_rel, marker, citations, entries, tracked,
               files_too):
    """A finding for each skill, and with `files_too` each file, that is the
    Home of a lesson and does not cite it."""
    lessons = cfg.section('lessons')
    fields = lessons.get('fields', ['Home', 'Enforced'])
    home_field = lessons.get('home-column', 'Home')
    extensions = cfg.section('lesson-refs').get('extensions')
    skills, _ = skill_dirs(root, cfg)
    suffixes = all_suffixes(tracked)
    findings = []
    for line_number, number, line in entries:
        home = field_of(line, home_field, fields) or ''
        homes = {}      # what to call a Home: the files that count for it
        for mention in SKILL_MENTION.finditer(home):
            name = mention.group(1) or mention.group(2)
            if name in skills:
                homes[f'skill `{name}`'] = [
                    *without_symlinks(skills[name].rglob('*.md'),
                                      skills[name]),
                    *([root / extensions / f'{name}.md'] if extensions
                      else [])]
        if files_too:
            for mention in HOME_PATH.finditer(home):
                token = mention.group(1)
                if resolves(token, tracked, suffixes):
                    name = normalize(token)
                    homes[f'`{token}`'] = [
                        root / path for path in sorted(tracked)
                        if path == name or path.endswith('/' + name)]
        findings += [
            Finding('LESSON NOT CITED', f'{page_rel}:{line_number}',
                    f'{called} is the Home of {marker}{number} and does not '
                    'cite it', see=CITE_SEE)
            for called, paths in homes.items()
            if not any(number in citations.in_text(_text(path))
                       for path in paths)]
    return findings


def _text(path):
    """The text of a file, or '' when it is missing or not text."""
    try:
        return read_text(path) if path.is_file() else ''
    except NotText:
        return ''
