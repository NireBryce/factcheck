"""retells: a doc section that retells a section of a skill was compared
with it after the last change to either one.

A skill tells an agent how to do a task, and a wiki page may tell a person
how to do the same task in other words. No program can tell whether the two
still agree, so the page records which versions were last compared. A
marker line, usually right under the page's heading, names the skill and
the slug of one of its headings:

    <!-- retells: ship#promoting-to-main skill=1a2b3c4d here=5e6f7a8b -->

`skill` is a digest of that section of the skill, and `here` a digest of
the section the marker is in, both including their subsections. Without
`#<slug>`, the marker covers the whole skill. A section that retells
several takes one marker for each. A digest ignores line wrapping and the
markers themselves. A marker inside a code fence is an example, and is not
read.

Findings, all hard, over the `docs` scope:
- **STALE RETELLING**: a digest is missing or differs. The message says
  which side changed. Compare the two sections, make the matching edit,
  then record the comparison with `factcheck fix-retells <page>`.
- **BROKEN RETELLING**: the marker is malformed, or names a skill or a
  heading that does not exist.

`fix-retells` only records digests. It cannot tell whether anyone compared
the text. The skills are the ones in `.agents/skills/`. Fixture tests:
tests/test_retells.py.
"""
import hashlib
import re
from pathlib import Path

from factcheck.findings import Finding
from factcheck.fixers import fixer
from factcheck.mdcore import fences
from factcheck.mdcore.headings import HEADING
from factcheck.mdcore.slugs import github_slug
from factcheck.registry import check
from factcheck.textfile import read_text

SKILLS = '.agents/skills'
MARKER = re.compile(r'^<!--\s*retells:\s*(?P<body>.*?)\s*-->\s*$')
BODY = re.compile(r'^(?P<skill>[a-z0-9-]+)(?:#(?P<slug>[^\s#]+))?'
                  r'(?:\s+skill=(?P<skill_digest>[0-9a-f]{8})'
                  r'\s+here=(?P<here_digest>[0-9a-f]{8}))?$')
SEE = ("compare the two sections and make the matching edit, then run "
       "`factcheck fix-retells <page>` (skill `wiki-sync`)")


class BrokenMarker(ValueError):
    """A marker that is malformed or names something that isn't there."""


def headings(text):
    """[(line number, level, slug)] for each heading outside a fence."""
    seen, found = {}, []
    for number, line, kind in fences.scan_lines(text):
        match = HEADING.match(line) if kind == fences.TEXT else None
        if match:
            found.append((number, len(match.group(1)),
                          github_slug(match.group(2), seen)))
    return found


def digest(text, start=None):
    """Eight hex digits for the section whose heading is on line `start`,
    or for the whole text. The section ends at the next heading of the same
    or a higher level."""
    end = None
    if start is not None:
        level = next(level for number, level, _ in headings(text)
                     if number == start)
        end = next((number for number, other, _ in headings(text)
                    if number > start and other <= level), None)
    words = []
    for number, line, kind in fences.scan_lines(text):
        inside = ((start is None or number >= start)
                  and (end is None or number < end))
        if inside and not (kind == fences.TEXT and MARKER.match(line)):
            words.extend(line.split())
    return hashlib.sha256(' '.join(words).encode()).hexdigest()[:8]


def markers(text):
    """[(line number, marker body)] for each marker outside a fence."""
    return [(number, match.group('body'))
            for number, line, kind in fences.scan_lines(text)
            if kind == fences.TEXT and (match := MARKER.match(line))]


def compare(root, text, number, body):
    """(target, recorded digests, current digests) for the marker on line
    `number`, each pair of digests as (skill, here). Raises BrokenMarker."""
    parsed = BODY.match(body)
    if not parsed:
        raise BrokenMarker(f"can't read {body!r}: write `<skill>` or "
                           f"`<skill>#<heading slug>`")
    skill, slug = parsed.group('skill', 'slug')
    path = root / SKILLS / skill / 'SKILL.md'
    if not path.is_file():
        raise BrokenMarker(f"no skill {skill!r} in {SKILLS}")
    skill_text, start = read_text(path), None
    if slug:
        start = next((line for line, _, other in headings(skill_text)
                      if other == slug), None)
        if start is None:
            raise BrokenMarker(f"skill {skill!r} has no heading with the "
                               f"slug {slug!r}")
    above = [line for line, _, _ in headings(text) if line < number]
    if not above:
        raise BrokenMarker("the marker is above the page's first heading")
    return (skill + (f'#{slug}' if slug else ''),
            parsed.group('skill_digest', 'here_digest'),
            (digest(skill_text, start), digest(text, above[-1])))


@check('retells', reads={})
def check_retells(root, cfg):
    findings = []
    for path in cfg.scope('docs'):
        text = read_text(path)
        for number, body in markers(text):
            where = f'{path}:{number}'
            try:
                target, recorded, current = compare(root, text, number, body)
            except BrokenMarker as error:
                findings.append(Finding('BROKEN RETELLING', where,
                                        str(error), see=SEE))
                continue
            if recorded == current:
                continue
            if recorded == (None, None):
                changed = "it has not been compared yet"
            else:
                sides = [side for side, old, new in zip(
                    ('the skill', 'this section'), recorded, current)
                    if old != new]
                changed = f"{' and '.join(sides)} changed since they were compared"
            findings.append(Finding(
                'STALE RETELLING', where,
                f"this section retells skill `{target}`, and {changed}",
                see=SEE))
    return findings


@fixer('fix-retells', reads={})
def fix_retells(root, cfg, files):
    """Records the current digests in each page's markers, after someone
    has compared the sections. Returns 1 if a marker is broken."""
    status = 0
    for name in files:
        path = Path(name) if Path(name).is_absolute() else Path.cwd() / name
        text = read_text(path)
        lines = text.split('\n')
        for number, body in markers(text):
            try:
                target, recorded, current = compare(root, text, number, body)
            except BrokenMarker as error:
                print(f"{name}:{number}: {error}")
                status = 1
                continue
            if recorded != current:
                lines[number - 1] = (f"<!-- retells: {target} "
                                     f"skill={current[0]} here={current[1]} -->")
                print(f"recorded  {name}:{number} ({target})")
        new_text = '\n'.join(lines)
        if new_text != text:
            path.write_text(new_text, encoding='utf-8')
    return status
