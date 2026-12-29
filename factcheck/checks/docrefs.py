"""docrefs: cross-references that the narrower checks do not read, and
counts that will go out of date.

- It reports `just agent <helper>` where the just module at `agent-module`
  has no recipe of that name. (The `recipes` check looks up only the first
  word, `agent`.) Other modules are not checked.
- It reports a local `<skills-dir>/<name>` path, or the words "skill some-name"
  without backticks, when no skill directory has that name. Without
  backticks the name must have a hyphen, because "skill set" is ordinary
  prose.
- It reports a backticked path under a directory listed in `moved-dirs`,
  which maps each old directory to its new one.
- It reports a sentence that names one markdown page and a quoted section
  title when that page has no such heading. The title may be part of the
  heading, and case and punctuation are ignored. A page name that could
  mean more than one file is skipped.
- BARE COUNT is a number (from three up, because "two" usually means a
  pair rather than a count that can go out of date) directly before a
  countable noun, unless the sentence names that many items itself, ends
  in a colon, carries a date or "as of", or opts out with
  `<!-- count-ok: reason -->`. Quoted text, `code` spans, fenced code and
  generated regions are not read."""
import re

from ..config import without_symlinks
from ..findings import Finding, at_line
from ..mdcore import fences
from ..mdcore.headings import iter_headings
from ..registry import check
from .recipes import JUST_MENTION, justfile_recipes
from .skills import skill_dirs, unknown_skill_where
from ..textfile import read_text

SEE = ("a reference the repo stopped agreeing with: fix the doc or find "
       "where the thing went")

# A URL, or a `github.com/` or `www.` address written without its scheme.
# Parentheses that close belong to the URL; a lone `)` ends a markdown link.
# The URL also ends where a local path can start straight after it: at `|`,
# the next cell of a table row, at `**`, and at a comma before a dot.
# The limit on the scheme's length keeps a long dotted word from taking
# quadratic time.
URL = re.compile(r'''
    (?: \b[a-z][a-z0-9+.-]{0,20}:// | (?<![\w./-])(?:www\.|github\.com/) )
    (?: \([^\s<>"`()|]*\) | (?!\*\*|,\.)[^\s<>"`)|] )+''', re.I | re.X)

# "skill wiki-sync" with no backticks. The name must have a hyphen, because
# "skill set" is ordinary prose.
SKILL_PLAIN = re.compile(r'\b[Ss]kills? ([a-z]+(?:-[a-z]+)+)\b')
QUOTED_SECTION = re.compile(
    r'["\u201c]([^"\u201c\u201d\n]{3,80})["\u201d]\s+(?:section|heading)\b'
    r'|\b(?:section|heading)\s+["\u201c]([^"\u201c\u201d\n]{3,80})["\u201d]')
MD_REF = re.compile(r'`([\w./-]+\.md)`|\]\(([\w./-]+\.md)(?:#[^)]*)?\)')
SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z])|\n\s*\n')

# Number words for a bare count. "two" is listed only so that a word's
# value is its index + 2; the pattern uses COUNT_WORDS[1:], because "two
# files" usually means a pair rather than a count that can go out of date.
# A bare count is a count of 3 or more, at most one other word, then a
# countable noun ("five files", "12 NixOS hosts"). `(?<!\bof )` skips the M
# in "N of M modules", which is a measurement.
COUNT_WORDS = ('two three four five six seven eight nine ten eleven twelve '
               'thirteen fourteen fifteen sixteen seventeen eighteen '
               'nineteen twenty').split()
# The nouns counted when `[docrefs] count-nouns` is not set. An empty list
# turns BARE COUNT off.
COUNT_NOUNS = ['files', 'modules', 'subdirectories', 'hosts', 'recipes',
               'skills']
COUNT_OK = re.compile(r'<!--\s*count-ok:[^>]*-->')
DATED = re.compile(r'\d{4}-\d{2}-\d{2}|\bas of\b|\bat the time\b', re.I)
NAMED = re.compile(r'`[^`\n]+`|\]\([^)]+\)')
# A generated region (factcheck/genregions.py). The `generated` check keeps
# its numbers current, so they are not bare counts.
GEN_REGION = re.compile(
    r'(?ms)^<!-- generated:[\w-]+\b[^\n]*?-->[ \t]*\n.*?'
    r'^<!-- /generated -->[ \t]*$')
QUOTED = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d|`[^`\n]*`')


def _count_value(tok):
    tok = tok.lower().replace(',', '')
    return int(tok) if tok.isdigit() else COUNT_WORDS.index(tok) + 2


def _blank(match):
    return re.sub(r'[^\n]', ' ', match.group(0))


def _split(pattern, text, start=0):
    """Yields (offset, piece) for the pieces of `text` that `pattern`
    separates. The offsets count from `start`."""
    begin = 0
    for match in re.finditer(pattern, text):
        yield start + begin, text[begin:match.start()]
        begin = match.end()
    yield start + begin, text[begin:]


def _offset_before_joining(original, joined, offset):
    """The offset in `original` of the character at `offset` in `joined`,
    which is `original` with each run of whitespace made one space. The
    character may not be a space."""
    before = len(joined[:offset].replace(' ', ''))
    return next(match.start() for index, match
                in enumerate(re.finditer(r'\S', original)) if index == before)


def _bare_count_rx(nouns):
    # The digits after a comma or a point are part of the number before it:
    # `2,303 files` is one count, and `Python 3.11 files` is none.
    return re.compile(
        r'(?<!\bof )(?<!\d[.,])\b'
        r'(?P<n>[1-9]\d{0,2}(?:,\d{3})+|[3-9]|[1-9]\d+|'
        + '|'.join(COUNT_WORDS[1:]) + r')'
        r'(?:\s+[A-Za-z][\w-]*)?\s+(?:' + '|'.join(map(re.escape, nouns))
        + r')\b', re.I)


def bare_counts(text, nouns=None):
    """Yields (count_token, sentence, offset of the count in `text`) for
    each bare count in `text`."""
    nouns = COUNT_NOUNS if nouns is None else nouns
    if not nouns:
        return
    rx = _bare_count_rx(nouns)
    text = fences.blank_fences(GEN_REGION.sub(_blank, text))
    for para_start, para in _split(r'\n\s*\n', text):
        if COUNT_OK.search(para):
            continue
        for item_start, item in _split(
                r'\n(?=\s*(?:[-*]|\d+\.)\s)', para, para_start):
            for sent_start, original in _split(
                    r'(?<=[.!?])\s+(?=[A-Z])', item, item_start):
                sent = ' '.join(original.split())
                # Blank quoted text ("all four files") and `code` spans,
                # which mention a count without claiming it.
                match = rx.search(QUOTED.sub(_blank, sent))
                if not match or DATED.search(sent) or sent.endswith(':'):
                    continue
                if len(NAMED.findall(sent)) >= _count_value(match.group('n')):
                    continue
                yield (match.group('n'), sent,
                       sent_start + _offset_before_joining(
                           original, sent, match.start()))


def _norm_heading(text):
    return re.sub(r'[^a-z0-9 ]+', '', text.lower().replace('`', '')).split()


def _resolve_md(root, doc, ref, pages):
    """The one real file a markdown reference means, or None if it is
    missing or ambiguous; the caller then skips the sentence."""
    cands = {(doc.parent / ref).resolve(), (root / ref).resolve()}
    cands = {candidate for candidate in cands if candidate.is_file()}
    if not cands and '/' not in ref:
        cands = {page.resolve() for page in pages if page.name == ref}
    return cands.pop() if len(cands) == 1 else None


def _helper_findings(rel, text, recipes, agent_path):
    """`just agent <helper>` naming no recipe among `recipes`, those of
    the module at `agent_path`."""
    findings = []
    for match in JUST_MENTION.finditer(text):
        tokens = match.group(1).split()
        if len(tokens) < 2 or tokens[0] != 'agent':
            continue
        helper = tokens[1]
        if not re.fullmatch(r'[a-z][\w-]*', helper):
            continue  # a placeholder or a flag
        if helper not in recipes:
            findings.append(Finding(
                'UNKNOWN HELPER', at_line(rel, text, match.start()),
                f"`just {match.group(1)}` -- '{helper}' is not a recipe "
                f"in {agent_path}", see=SEE))
    return findings


def _skill_findings(rel, text, patterns, real, skills_dirs):
    findings = []
    local_text = URL.sub(_blank, text)
    for pattern in patterns:
        for mention in pattern.finditer(local_text):
            name = mention.group(1)
            line = text[text.rfind('\n', 0, mention.start()) + 1:
                        text.find('\n', mention.end())]
            if 'git log' in line:
                continue  # a `git log -- <path>` command names a removed skill
            if name not in real:
                findings.append(Finding(
                    'UNKNOWN SKILL', at_line(rel, text, mention.start()),
                    f"'{name}' {unknown_skill_where(name, skills_dirs)}",
                    see=SEE))
    return findings


def _moved_path_findings(rel, text, moved):
    """Backticked paths under a directory that `moved` maps elsewhere."""
    findings = []
    for old, new in moved.items():
        for match in re.finditer(
                r'`[^`\n]*' + re.escape(old) + r'[^`\n]*`', text):
            findings.append(Finding(
                'MOVED PATH', at_line(rel, text, match.start()),
                f"{match.group(0)} -- {old} is now {new}", see=SEE))
    return findings


def _bare_count_findings(rel, text, nouns):
    return [Finding(
        'BARE COUNT', at_line(rel, text, offset),
        f"'{count} ...' -- {sent[:100]}", see=(
            "a count of repo things rots: point at where the "
            "list lives or name the items; a dated record takes "
            "a date or 'as of', else <!-- count-ok: reason -->"))
        for count, sent, offset in bare_counts(text, nouns)]


def _section_findings(root, path, rel, text, pages):
    """A quoted section name next to a page reference, where that page has
    no such heading."""
    findings = []
    for start, original in _split(SENTENCE_SPLIT, text):
        sentence = ' '.join(original.split())
        refs = list(MD_REF.finditer(sentence))
        if len({match.group(1) or match.group(2) for match in refs}) != 1:
            continue
        ref = refs[0]
        for quote in QUOTED_SECTION.finditer(sentence):
            # The quote must be close to the page reference, with no
            # backticked name and no "skill" between them. Otherwise the
            # title likely belongs to something else the sentence names.
            first, second = sorted((ref.span(), quote.span()))
            gap = sentence[first[1]:second[0]]
            if len(gap) > 45 or '`' in gap or 'skill' in gap.lower():
                continue
            target = _resolve_md(root, path, ref.group(1) or ref.group(2),
                                 pages)
            if target is None:
                continue
            quoted = quote.group(1) or quote.group(2)
            want = _norm_heading(quoted)
            heads = [_norm_heading(heading)
                     for _, heading in iter_headings(read_text(target))]
            if want and not any(
                    any(heading[offset:offset + len(want)] == want
                        for offset in range(len(heading) - len(want) + 1))
                    for heading in heads):
                offset = start + _offset_before_joining(
                    original, sentence, quote.start())
                findings.append(Finding(
                    'UNKNOWN SECTION', at_line(rel, text, offset),
                    f'heading "{quoted}" is not in '
                    f'{target.relative_to(root)}', see=SEE))
    return findings


def _scanned_files(cfg, root, skills_dirs):
    """The docs scope plus every markdown file under the skills dirs. The
    scope often covers those too (the default `**/*.md` does), so each file
    is listed once; read twice, its findings would print twice."""
    skill_files = [
        path for name in skills_dirs if (root / name).is_dir()
        for path in without_symlinks((root / name).rglob('*.md'),
                                     root / name)]
    return dict.fromkeys(cfg.scope('docs') + skill_files)


@check('docrefs', order=170,
       reads={'docrefs': ('agent-module', 'moved-dirs', 'count-nouns',
                          'exempt'),
              'skills': ('dirs',)})
def check_docrefs(root, cfg):
    settings = cfg.section('docrefs')
    agent_path = settings.get('agent-module', '.agents/scripts/agent.just')
    moved = settings.get('moved-dirs', {})
    nouns = settings.get('count-nouns', COUNT_NOUNS)
    # `exempt`: regexes over repo-relative paths whose BARE COUNT findings
    # are skipped. Empty by default.
    exempt = [re.compile(rx) for rx in settings.get('exempt', ())]
    # Every configured skills dir, as `skills` reads them.
    real, skills_dirs = skill_dirs(root, cfg)

    recipes = None
    if agent_path and (root / agent_path).exists():
        recipes = justfile_recipes(root / agent_path)
    pages = cfg.scope('pages')
    # With no skills dir configured there is no skill to resolve a name
    # against, so skill mentions are not checked; an empty alternation
    # would also match every `/word`.
    skill_patterns = ()
    if skills_dirs:
        skill_path = re.compile(
            '(?:' + '|'.join(re.escape(name.rstrip('/'))
                             for name in skills_dirs)
            + r')/([A-Za-z][\w-]*)')
        skill_patterns = (skill_path, SKILL_PLAIN)

    findings = []
    for path in _scanned_files(cfg, root, skills_dirs):
        text = read_text(path)
        rel = (path.relative_to(root).as_posix()
               if path.is_relative_to(root) else str(path))
        if recipes is not None:
            findings += _helper_findings(rel, text, recipes, agent_path)
        findings += _skill_findings(rel, text, skill_patterns, real,
                                    skills_dirs)
        findings += _moved_path_findings(rel, text, moved)
        if not any(rx.search(rel) for rx in exempt):
            findings += _bare_count_findings(rel, text, nouns)
        findings += _section_findings(root, path, rel, text, pages)
    return findings
