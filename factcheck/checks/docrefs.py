"""docrefs: four cross-reference shapes the narrower checks miss, plus the
bare-count rule.

- `just agent <helper>` where the helper names no recipe in the just
  module at `agent-module` (the `recipes` check looks up only the first
  word, `agent`). Other modules are not checked.
- a `<skills-dir>/<name>` path, or an unquoted hyphenated "skill
  some-name", naming no skill directory. Hyphenated only: a plain "skill
  set" is prose.
- a backticked path under a directory that moved (a data table -- adding
  a future move is one config line).
- a sentence naming exactly one markdown page AND a quoted "…section"
  where that page has no such heading (normalized substring,
  case-insensitive; an ambiguous page reference is skipped, never
  flagged).
- BARE COUNT: a number (from three up, because "two" usually means a
  pair rather than a count that can go out of date) directly before a
  countable noun, unless the sentence names that many items itself, ends
  in a colon, carries a date or "as of", or opts out with
  `<!-- count-ok: reason -->`. Quoted examples and
  `code` spans are mentions, not claims; fenced code and generated
  regions are never scanned."""
import re

from ..config import without_symlinks
from ..findings import Finding
from ..mdcore import fences
from ..mdcore.headings import iter_headings
from ..registry import check
from .recipes import JUST_MENTION, justfile_recipes
from .skills import skill_dirs, unknown_skill_where
from ..textfile import read_text

SEE = ("a reference the repo stopped agreeing with: fix the doc or find "
       "where the thing went")

# "skill wiki-sync" with no backticks. Hyphenated names only: a plain
# "skill set" is prose.
SKILL_PLAIN = re.compile(r'\b[Ss]kills? ([a-z]+(?:-[a-z]+)+)\b')
QUOTED_SECTION = re.compile(
    r'["\u201c]([^"\u201c\u201d\n]{3,80})["\u201d]\s+(?:section|heading)\b'
    r'|\b(?:section|heading)\s+["\u201c]([^"\u201c\u201d\n]{3,80})["\u201d]')
MD_REF = re.compile(r'`([\w./-]+\.md)`|\]\(([\w./-]+\.md)(?:#[^)]*)?\)')
SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z])|\n\s*\n')

# Number words for a bare count. "two" is listed only so that a word's
# value is its index + 2; the pattern uses COUNT_WORDS[1:], because "two
# files" is usually the pair idiom, not a tally that goes stale.
# A bare count is a count of 3 or more, at most one other word, then a
# countable noun ("five files", "12 NixOS hosts"). `(?<!\bof )` skips
# the M in "N of M modules", which is a measurement.
COUNT_WORDS = ('two three four five six seven eight nine ten eleven twelve '
               'thirteen fourteen fifteen sixteen seventeen eighteen '
               'nineteen twenty').split()
# The nouns counted when `[docrefs] count-nouns` names none.
COUNT_NOUNS = ['files', 'modules', 'subdirectories', 'hosts', 'recipes',
               'skills']
COUNT_OK = re.compile(r'<!--\s*count-ok:[^>]*-->')
DATED = re.compile(r'\d{4}-\d{2}-\d{2}|\bas of\b|\bat the time\b', re.I)
NAMED = re.compile(r'`[^`\n]+`|\]\([^)]+\)')
# The generated-region convention: a region's contents are generated, so
# its numbers are claims the region machinery owns, not prose to flag.
GEN_REGION = re.compile(
    r'(?ms)^<!-- generated:[\w-]+\b[^\n]*?-->[ \t]*\n.*?'
    r'^<!-- /generated -->[ \t]*$')
QUOTED = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d|`[^`\n]*`')


def _count_value(tok):
    tok = tok.lower()
    return int(tok) if tok.isdigit() else COUNT_WORDS.index(tok) + 2


def _bare_count_rx(nouns):
    return re.compile(
        r'(?<!\bof )\b(?P<n>[3-9]|[1-9]\d+|' + '|'.join(COUNT_WORDS[1:]) + r')'
        r'(?:\s+[A-Za-z][\w-]*)?\s+(?:' + '|'.join(map(re.escape, nouns))
        + r')\b', re.I)


def bare_counts(text, nouns=None):
    """Yield (count_token, sentence) for each unaccompanied bare count."""
    rx = _bare_count_rx(nouns or COUNT_NOUNS)
    text = fences.blank_fences(GEN_REGION.sub('', text))
    for para in re.split(r'\n\s*\n', text):
        if COUNT_OK.search(para):
            continue
        for item in re.split(r'\n(?=\s*(?:[-*]|\d+\.)\s)', para):
            for sent in re.split(r'(?<=[.!?])\s+(?=[A-Z])', item):
                sent = ' '.join(sent.split())
                # Quoted examples ("all four files") and `code` spans are
                # mentions, not claims; "N of M modules" is a measurement.
                match = rx.search(QUOTED.sub(' ', sent))
                if not match or DATED.search(sent) or sent.endswith(':'):
                    continue
                if len(NAMED.findall(sent)) >= _count_value(match.group('n')):
                    continue
                yield match.group('n'), sent


def _norm_heading(text):
    return re.sub(r'[^a-z0-9 ]+', '', text.lower().replace('`', '')).split()


def _resolve_md(root, doc, ref, pages):
    """The one real file a markdown reference means, or None if it is
    missing or ambiguous (then the sentence is skipped, never flagged)."""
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
            continue  # a placeholder or flag, not a helper name
        if helper not in recipes:
            findings.append(Finding(
                'UNKNOWN HELPER', rel,
                f"`just {match.group(1)}` -- '{helper}' is not a recipe "
                f"in {agent_path}", see=SEE))
    return findings


def _skill_findings(rel, text, patterns, real, skills_dirs):
    findings = []
    for pattern in patterns:
        for mention in pattern.finditer(text):
            name = mention.group(1)
            line = text[text.rfind('\n', 0, mention.start()) + 1:
                        text.find('\n', mention.end())]
            if 'git log' in line:
                continue  # `git log -- <path>` finds a REMOVED skill
            if name not in real:
                findings.append(Finding(
                    'UNKNOWN SKILL', rel,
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
                'MOVED PATH', rel,
                f"{match.group(0)} -- {old} is now {new}", see=SEE))
    return findings


def _bare_count_findings(rel, text, nouns):
    return [Finding(
        'BARE COUNT', rel,
        f"'{count} ...' -- {sent[:100]}", see=(
            "a count of repo things rots: point at where the "
            "list lives or name the items; a dated record takes "
            "a date or 'as of', else <!-- count-ok: reason -->"))
        for count, sent in bare_counts(text, nouns)]


def _section_findings(root, path, rel, text, pages):
    """A quoted section name next to a page reference, where that page has
    no such heading."""
    findings = []
    for sentence in SENTENCE_SPLIT.split(text):
        sentence = ' '.join(sentence.split())
        refs = list(MD_REF.finditer(sentence))
        if len({match.group(1) or match.group(2) for match in refs}) != 1:
            continue
        ref = refs[0]
        for quote in QUOTED_SECTION.finditer(sentence):
            # The quote must sit right next to the page reference, with
            # no other backticked name or "skill" between: otherwise the
            # heading belongs to some other page in the sentence.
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
                findings.append(Finding(
                    'UNKNOWN SECTION', rel,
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
