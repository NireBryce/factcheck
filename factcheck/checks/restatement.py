"""restatement: prose stated twice across the docs.

"One pointer per fact": an instructions file carries the always-loaded
summary, skills the on-demand detail, deeper docs the full account, and
a fact stated twice in prose across them is a future stale claim -- the
next change fixes one copy and leaves the other. This check is the
mechanical half: shared word 8-grams between every pair of docs in the
docs scope, merged into contiguous spans, a pair reported once its spans
add up to `min-words`.

Every finding is REVIEW. Some overlap is by design (a one-line index
entry and the article it summarises, a quoted command whose one true home
is a table), and only a reader can say which copy should go. Excluded from
matching: fenced code (commands legitimately repeat), H1 lines (titles
repeat their index entries), `## Contents` blocks (navigation), and
copies kept on purpose: marked blocks (`<!-- block:name -->` to
`<!-- /block:name -->`, see factcheck/markers.py), which the `blocks` or
`mirrors` check compares with their source, and generated regions
(factcheck/genregions.py), which the `generated` check compares with
theirs. A page whose block markers are malformed is matched whole; the
`blocks` check reports the markers.

A `<page>.md` / `<page><suffix>.md` sibling pair (the `siblings` check's
convention) restates its source densely on purpose, so it is held back
unless `siblings = true`; counting it would bury every real hit.

    [restatement]
    enable = true
    min-words = 12          # a pair under this isn't reported
    top = 15                # most-overlapping pairs first
    siblings = false        # rank the by-design sibling pairs in too
    exempt-pairs = [["^docs/lessons\\.md$", "^docs/lessons/"]]

`exempt-pairs` lists by-design pairs as [regex, regex] over repo paths;
a pair matching both, in either order, is not reported.

Ported from the check_restatement.py script of the repo factcheck was
extracted from.
"""
import collections
import re

from ..findings import Finding
from ..genregions import REGION
from ..markers import MarkerError, scan
from ..mdcore import fences
from ..registry import check
from ..textfile import read_text

NGRAM = 8
HEADING = re.compile(r"^#+\s")
CONTENTS = re.compile(r"^##\s+Contents\s*$")
WORD = re.compile(r"[a-z0-9_]['a-z0-9_.-]*")
SEE = ("the same prose in two docs: keep the fact in one place and point "
       "to it from the other, unless the overlap is by design")


def copy_lines(text):
    """Line numbers inside marked blocks and generated regions, their
    marker lines included. Malformed block markers count no block lines."""
    try:
        blocks = scan(text)
    except MarkerError:
        blocks = {}
    lines = {number for first, last in blocks.values()
             for number in range(first - 1, last + 2)}
    unfenced = fences.blank_fences(text)
    for region in REGION.finditer(unfenced):
        first = unfenced.count('\n', 0, region.start()) + 1
        last = unfenced.count('\n', 0, region.end()) + 1
        lines.update(range(first, last + 1))
    return lines


def words_of(text):
    """[(word, lineno)], with fenced lines, H1 lines, the Contents block,
    marked blocks and generated regions dropped, so by-design repeats
    don't register."""
    tagged = []
    in_contents = False
    in_copy = copy_lines(text)
    for lineno, line, in_fence in fences.iter_lines(text):
        if in_fence or lineno in in_copy:
            continue
        if CONTENTS.match(line):
            in_contents = True
            continue
        if in_contents:
            if HEADING.match(line):
                in_contents = False
            else:
                continue
        if line.startswith("# "):
            continue
        for word in WORD.findall(line.lower()):
            tagged.append((word, lineno))
    return tagged


def spans_from_shared(shared):
    """Merges (pos_a, pos_b) shingle hits that advance together by one word
    into contiguous spans: [[start_a, start_b, shingles]]."""
    spans = []
    for pa, pb in sorted(shared):
        if spans and pa == spans[-1][0] + 1 and pb == spans[-1][1] + 1:
            spans[-1][2] += 1
        else:
            spans.append([pa, pb, 1])
    return spans


def is_sibling_pair(a, b, suffix):
    tail = f"{suffix}.md"
    for x, y in ((a, b), (b, a)):
        if x.endswith(tail) and x[:-len(tail)] + ".md" == y:
            return True
    return False


def overlaps(files, min_words):
    """[(words, (a, b), spans)] for every pair sharing min_words+, most
    first. `files` is {name: [(word, lineno)]}."""
    # One position per shingle per file, its first: a passage repeated
    # inside one doc (a footer, a table row) would otherwise pair every
    # copy with every copy elsewhere, quadratic in the repeats.
    index = collections.defaultdict(dict)
    for name, tagged in files.items():
        words = [w for w, _ in tagged]
        for i in range(len(words) - NGRAM + 1):
            index[tuple(words[i:i + NGRAM])].setdefault(name, i)
    pairs = collections.defaultdict(list)
    for positions in index.values():
        names = sorted(positions)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                pairs[(a, b)].append((positions[a], positions[b]))
    out = []
    for (a, b), shared in pairs.items():
        spans = spans_from_shared(shared)
        # Overlapping spans can't share more words than the shorter doc has.
        total = min(sum(n + NGRAM - 1 for _, _, n in spans),
                    len(files[a]), len(files[b]))
        if total >= min_words:
            out.append((total, (a, b), spans))
    out.sort(reverse=True)
    return out


@check('restatement', order=170)
def check_restatement(root, cfg):
    s = cfg.section('restatement')
    if not s.get('enable'):
        return []
    suffix = cfg.section('siblings').get('suffix', '-for-agents')
    try:
        exempt = [(re.compile(a), re.compile(b))
                  for a, b in s.get('exempt-pairs', [])]
    except (TypeError, ValueError, re.error) as e:
        return [Finding('BAD CONFIG',
                        str(cfg.source) if cfg.source else 'config',
                        f"[restatement] exempt-pairs must be a list of "
                        f"[regex, regex] pairs: {e}")]
    files = {doc.relative_to(root).as_posix(): words_of(read_text(doc))
             for doc in cfg.scope('docs')}

    def held_back(a, b):
        if not s.get('siblings') and is_sibling_pair(a, b, suffix):
            return True
        return any((x.search(a) and y.search(b)) or (x.search(b)
                   and y.search(a)) for x, y in exempt)

    hits = [h for h in overlaps(files, s.get('min-words', 12))
            if not held_back(*h[1])]
    findings = []
    for total, (a, b), spans in hits[:s.get('top', 15)]:
        pa, pb, n = max(spans, key=lambda sp: sp[2])
        length = n + NGRAM - 1
        words = [w for w, _ in files[a]]
        text = " ".join(words[pa:pa + length])
        # The path points at the longest shared span in `a`, as other
        # checks' `path:line` do; the message names where it is in `b`.
        findings.append(Finding(
            'RESTATEMENT', f"{a}:{files[a][pa][1]}",
            f"~{total} words shared with {b}:{files[b][pb][1]} "
            f"({len(spans)} span(s), longest {length}w): "
            f"“{text[:100]}”",
            review=True, see=SEE))
    return findings
