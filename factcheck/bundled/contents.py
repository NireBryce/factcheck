"""contents: a page's `## Contents` block lists the page's own headings.
The fixer `fix-contents` rewrites a block that does not.

The check has two findings:

- **stale**: the page has a block, and its list does not match the page's
  headings, because someone renamed, added or removed a heading without
  regenerating the block.
- **missing**: the page should have a block and does not. Without this
  finding, a page whose block was deleted would pass.

The check skips a page with no `##` headings, because it has nothing to
list, and the fixer does not write an empty block.
`[contents] min-headings` (default 1) raises that minimum for the missing
finding only: a page with fewer `##` headings needs no block, so a short
page doesn't need an exempt pattern of its own. When a short page does have
a block, the check still compares it with the headings.

`fix-contents` fixes every finding here (and a broken anchor pointing at
the page's own Contents block): it rewrites the block in place. It
replaces only the contiguous run of Contents entry lines, indented ones
included, so prose between the list and the next heading is kept."""
import re

from ..findings import Finding
from ..registry import check
from ..fixers import fixer
from ..textfile import read_text

CONTENTS_HEADING = re.compile(r'^##\s+Contents\s*$', re.M)
CONTENTS_ITEM = re.compile(r'^-\s+\[(?P<text>.+)\]\(#(?P<slug>[^)]+)\)\s*$',
                           re.M)
CONTENTS_ITEM_LINE = re.compile(r'^-\s+\[.+\]\(#[^)]+\)\s*$')
NEXT_HEADING = re.compile(r'^##\s+', re.M)

SEE = ("regenerate with `factcheck fix-contents <page>`")

# Pages exempt from carrying a Contents block. This is not the siblings
# check's exempt list: a `-history.md` page needs no sibling but still
# carries a Contents block, so keep the two lists apart. A pattern that
# names one repo's layout belongs in that repo's config, not in this
# default.
DEFAULT_EXEMPT = (
    r'-for-agents\.md$',
)


def expected_contents_items(text):
    """[(heading_text, slug), ...] a fresh Contents block should list, in
    document order: the level-2 headings, except the one named `Contents`.
    Every heading on the page is slugged, not only the listed ones, because
    GitHub numbers repeated slugs across all of a page's headings."""
    from ..mdcore.headings import iter_headings
    from ..mdcore.slugs import github_slug
    seen = {}
    items = []
    for level, text_ in iter_headings(text):
        slug = github_slug(text_, seen)
        if level == 2 and text_.strip() != 'Contents':
            items.append((text_, slug))
    return items


def actual_contents_items(text):
    """[(heading_text, slug), ...] the page's existing block lists, or None
    if the page has no such section."""
    heading = CONTENTS_HEADING.search(text)
    if not heading:
        return None
    rest = text[heading.end():]
    end = NEXT_HEADING.search(rest)
    section = rest[:end.start()] if end else rest
    return [(item.group('text'), item.group('slug'))
            for item in CONTENTS_ITEM.finditer(section)]


@check('contents', order=100,
       reads={'contents': ('exempt', 'min-headings'),
              'dates': ('line',)})
def check_contents(root, cfg):
    findings = []
    section = cfg.section('contents')
    exempt = [re.compile(rx) for rx in
              section.get('exempt', DEFAULT_EXEMPT)]
    min_headings = max(1, int(section.get('min-headings', 1)))
    for path in cfg.scope('pages'):
        rel = path.relative_to(root).as_posix()
        text = read_text(path)
        actual = actual_contents_items(text)
        expected = expected_contents_items(text)
        if actual is None:
            if (len(expected) >= min_headings
                    and not any(rx.search(rel) for rx in exempt)):
                findings.append(Finding(
                    'MISSING CONTENTS', str(path),
                    f"has {len(expected)} `##` headings but no '## Contents' "
                    f"block, and isn't exempt -- add one with "
                    f"`factcheck fix-contents {path}`", see=SEE))
            continue
        if actual != expected:
            findings.append(Finding(
                'STALE CONTENTS', str(path),
                f"its '## Contents' list doesn't match its own headings -- "
                f"fix with `factcheck fix-contents {path}`", see=SEE))
    return findings


@fixer('fix-contents')
def fix_contents(root, cfg, files):
    """Rewrites each page's Contents block in place to match its current
    headings. Running it again changes nothing."""
    for file_arg in files:
        _regenerate(root, cfg, file_arg)


def _regenerate(root, cfg, file_arg):
    from pathlib import Path
    path = Path(file_arg)
    if not path.is_absolute():
        path = Path.cwd() / path
    text = read_text(path)
    items = expected_contents_items(text)
    if not items and not CONTENTS_HEADING.search(text):
        # There is nothing to list and no block to rewrite. An empty
        # Contents heading would add nothing for a reader, and the check
        # passes the page without one.
        print(f"SKIP {path}: no `##` headings to list")
        return
    block = '## Contents\n\n' + '\n'.join(
        f'- [{title}](#{slug})' for title, slug in items) + '\n'
    heading = CONTENTS_HEADING.search(text)
    if heading:
        rest = text[heading.end():]
        lines = rest.splitlines(keepends=True)
        index = 0
        while index < len(lines) and lines[index].strip() == '':
            index += 1
        while index < len(lines):
            # An entry at any indentation is part of the run. The block
            # lists `##` headings only, so a hand-written indented entry
            # for a `###` heading is replaced too. Stopping at one would
            # leave the old entries after it in place. A blank line is part
            # of the run only when another entry follows it, which keeps
            # any prose between the list and the next heading. Replacing
            # everything up to the next heading would delete that prose.
            if CONTENTS_ITEM_LINE.match(lines[index].lstrip()):
                index += 1
            elif lines[index].strip() == '':
                ahead = index
                while ahead < len(lines) and lines[ahead].strip() == '':
                    ahead += 1
                if ahead < len(lines) and CONTENTS_ITEM_LINE.match(
                        lines[ahead].lstrip()):
                    index = ahead
                else:
                    break
            else:
                break
        tail = heading.end() + sum(len(line) for line in lines[:index])
        new_text = text[:heading.start()] + block + text[tail:]
    else:
        lines = text.splitlines(keepends=True)
        if not lines or not lines[0].startswith('# '):
            print(f"SKIP {path}: no '# Title' line to insert Contents after")
            return
        insert_at = 1
        while insert_at < len(lines) and lines[insert_at].strip() == '':
            insert_at += 1
        # The last-modified line sits between the title and Contents, so
        # skip it too. Otherwise the new block would separate the title
        # from its date.
        from .dates import line_regex
        if insert_at < len(lines) and line_regex(cfg).match(lines[insert_at]):
            insert_at += 1
            while insert_at < len(lines) and lines[insert_at].strip() == '':
                insert_at += 1
        # Insert just above the first `##` heading, after any introduction.
        # The position after the title and date applies only when the page
        # has no `##` heading.
        first_heading = next(
            (index for index, line in enumerate(lines)
             if index >= insert_at and line.startswith('## ')), None)
        if first_heading is not None:
            insert_at = first_heading
        new_text = ''.join(lines[:insert_at]) + block + '\n' + ''.join(
            lines[insert_at:])
    if new_text != text:
        path.write_text(new_text)
        print(f"updated {path}")
    else:
        print(f"unchanged {path}")
