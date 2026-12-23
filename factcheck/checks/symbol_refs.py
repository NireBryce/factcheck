"""symbol-refs: reports a name given beside a path when the file does not
contain it.

The `paths` check tests that a backticked file exists. Docs also point at a
place inside a file, with a path followed by a list of names in
parentheses:

    `tests/test_discover.py` (RedactTest)
    `src/polymorph/discover.py` (`_safe`, `_id_shaped`)

This check reads the named file and requires each name to occur in it as
a whole word (so `_safe` does not match inside `_safely`). A parenthesis
counts only when every item is a bare or backticked identifier, optionally
dotted (`Class.method`, each part checked) or ending `()`; `(see below)`
or `(old, removed in v2)` is prose and is left alone. An item ending in
a file extension (`[paths] exts`) names a file, not a symbol, so a
parenthesis holding one, `` `settings.json` (`reader.py`) ``, is skipped.

  - When the path matches tracked files (by suffix, as in `paths`) and none
    of them contains a name, that is a hard finding.
  - When the path matches no tracked file, or the file is not text, the
    mention is skipped. The `paths` check reports a missing file.

The check is off by default, because a repo that keeps historical names
beside paths would get a finding for each one:

    [symbol-refs]
    enable = true

A line carrying `<!-- symbol-ok: reason -->` is skipped, for a name kept
on purpose. Fenced code is skipped. The check needs git, because only
tracked files count.

With `quoted = true` as well as `enable`, an item written in double quotes
is literal text the file must contain,

    `AGENTS.md` ("Say which rung you reached")
    `factcheck.toml` (`required-words`, "[siblings]")

which covers a phrase, a marker line or a key with punctuation. Runs of
whitespace count as one space on both sides, so a phrase wrapped across
lines in the file still matches. A quoted item can't contain `"`, `(` or
`)`. Without `quoted`, a parenthesis holding a double-quoted item is prose
and is skipped.
"""
import re

from ..findings import Finding
from ..gitfiles import NotAGitCheckout, tracked_files
from ..mdcore import fences
from ..registry import check
from .paths import DEFAULT_EXTS, normalize
from ..textfile import read_text

SYMBOL_OK = re.compile(r'<!--\s*symbol-ok:[^>]*-->')
MENTION = re.compile(
    r'`([\w./-]+\.\w+)(?::\d+(?:-\d+)?)?`\s*\(([^()]*)\)')
NAME = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?:\(\))?')
QUOTED = re.compile(r'"([^"]*)"')
SEE = ("a name beside a path that the file does not contain: a rename or "
       "removal the doc missed, or a deliberate historical name (mark it "
       "<!-- symbol-ok: reason -->)")


def names_in(parenthesised, exts=DEFAULT_EXTS):
    """The identifiers in `a, `b`, C.d()`, or None when any item is not
    one (the parenthesis is prose, not a name list) or is a file name
    (it ends in one of `exts`)."""
    items = items_in(parenthesised, exts, quoted=False)
    return None if items is None else [value for _, value in items]


def split_items(parenthesised):
    """The comma-separated items, not splitting inside double quotes, or
    None when a quote is left open."""
    items, current, inside = [], [], False
    for char in parenthesised:
        if char == '"':
            inside = not inside
        if char == ',' and not inside:
            items.append(''.join(current))
            current = []
        else:
            current.append(char)
    if inside:
        return None
    items.append(''.join(current))
    return items


def items_in(parenthesised, exts=DEFAULT_EXTS, quoted=False):
    """[('name', part) | ('text', literal)] for a parenthesis, in the
    order written, or None (the parenthesis is prose) when any
    comma-separated item is neither an identifier nor, with `quoted`, a
    single double-quoted literal, or is a file name. A comma inside quotes
    doesn't split an item. The file-name rule applies to names only: a
    quoted literal is text to find, whatever it ends in."""
    items = split_items(parenthesised) if quoted else parenthesised.split(',')
    if items is None:
        return None
    out = []
    for item in items:
        item = item.strip()
        if quoted and '"' in item:
            match = QUOTED.fullmatch(item)
            literal = ' '.join(match.group(1).split()) if match else ''
            if not literal:
                return None
            out.append(('text', literal))
            continue
        item = item.strip('`').strip()
        if not NAME.fullmatch(item) or item.endswith(tuple(exts)):
            return None
        out.extend(('name', part)
                   for part in item.removesuffix('()').split('.'))
    return out or None


def candidates(token, tracked):
    name = normalize(token)
    return [rel for rel in tracked
            if rel == name or rel.endswith('/' + name)]


def occurs(name, text):
    return re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', text)


def contains(literal, text):
    """`literal` in `text` with whitespace runs folded on both sides
    (`literal` arrives folded)."""
    return literal in ' '.join(text.split())


@check('symbol-refs', order=96,
       reads={'symbol-refs': ('enable', 'quoted'),
              'paths': ('exts',)})
def check_symbol_refs(root, cfg):
    if not cfg.section('symbol-refs').get('enable'):
        return []
    try:
        tracked = tracked_files(root)
    except NotAGitCheckout:
        return [Finding('SYMBOL-REFS NEEDS GIT', str(root),
                        "not a git checkout: `symbol-refs` reads "
                        "git-tracked files", review=True)]
    texts = {}

    def read(rel):
        if rel not in texts:
            try:
                texts[rel] = read_text(root / rel)
            except (OSError, UnicodeDecodeError):
                texts[rel] = None
        return texts[rel]

    exts = cfg.section('paths').get('exts', DEFAULT_EXTS)
    quoted = bool(cfg.section('symbol-refs').get('quoted'))
    findings = []
    for path in cfg.scope('docs'):
        rel = path.relative_to(root).as_posix()
        for lineno, line, line_kind in fences.scan_lines(read_text(path)):
            if line_kind != fences.TEXT or SYMBOL_OK.search(line):
                continue
            for mention in MENTION.finditer(line):
                target = mention.group(1)
                items = items_in(mention.group(2), exts, quoted)
                if items is None:
                    continue
                bodies = [body for body in (read(cand) for cand in
                                            candidates(target, tracked))
                          if body is not None]
                if not bodies:
                    continue
                for item_kind, value in items:
                    if item_kind == 'text':
                        if not any(contains(value, body) for body in bodies):
                            findings.append(Finding(
                                'MISSING TEXT', f'{rel}:{lineno}',
                                f'"{value}" does not occur in `{target}`',
                                see=SEE))
                    elif not any(occurs(value, body) for body in bodies):
                        findings.append(Finding(
                            'MISSING SYMBOL', f'{rel}:{lineno}',
                            f"`{value}` does not occur in `{target}`",
                            see=SEE))
    return findings
