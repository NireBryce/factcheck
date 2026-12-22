"""restatement: prose stated twice across the docs.

A fact written out in two docs goes stale when a later change updates
one copy and not the other, so each fact should live in one doc that the
others link to. This check finds candidates. It compares every pair of
docs in the docs scope by their shared runs of 8 consecutive words
(called shingles below), merges shingles that follow each other into
contiguous spans, and reports a pair once its spans add up to
`min-words` words.

Every finding is REVIEW. Some overlap is by design (a one-line index entry
and the article it summarises, or a command quoted from a table), and only
a reader can say which copy should go. The comparison leaves out fenced
code (commands repeat in many docs), H1 lines (index entries repeat
titles), `## Contents` blocks (they repeat headings), and copies kept on
purpose. Those copies are marked blocks (`<!-- block:name -->` to
`<!-- /block:name -->`, see factcheck/markers.py), which the `blocks` or
`mirrors` check compares with their source, and generated regions
(factcheck/genregions.py), which the `generated` check compares with
theirs. In a page whose block markers are malformed, the blocks are
compared too; the `blocks` check reports the markers.

A `<page>.md` / `<page><suffix>.md` sibling pair (the `siblings` check's
convention) states the same facts by design, so the check does not report
it unless `siblings = true`. Reporting such pairs would fill the `top` list
with overlap that is meant to be there.

    [restatement]
    enable = true
    min-words = 12          # a pair under this isn't reported
    top = 15                # report at most this many pairs, most-overlapping first
    siblings = false        # rank the by-design sibling pairs in too
    exempt-pairs = [["^docs/lessons\\.md$", "^docs/lessons/"]]

`exempt-pairs` lists by-design pairs as [regex, regex] over repo paths;
a pair matching both, in either order, is not reported.

Two more comparisons find repeats that runs of 8 words do not:

- Copied code. Fenced blocks are compared with each other, line by line
  (leading and trailing spaces ignored, blank lines dropped), and a pair
  of fences in two docs is reported when their matching lines reach
  `code-min-lines`, or reach `code-ratio` of the shorter fence and at
  least half of `code-min-lines`. A short command repeated across docs
  stays under both. On unless `code = false`.
- Paraphrase. With `paraphrase = true`, every section (the text under
  one heading) is compared with every section of the other docs by the
  words they use, each word weighted by how few sections use it
  (tf-idf cosine similarity), and a pair at `paraphrase-min` or above
  is reported. Two sections that explain the same thing in their own
  words score high; a short summary of a long section scores low, so
  this finds retold passages, not every summary. Sections with fewer
  than PARA_FLOOR distinct words are left out. Index pages and
  summaries also match by design, so it is off by default.

    code = true             # compare fenced blocks
    code-min-lines = 10
    code-ratio = 0.8
    paraphrase = false      # compare sections' wording
    paraphrase-min = 0.45   # cosine similarity, 0 to 1

Both use `top`, `siblings` and `exempt-pairs` like the prose comparison,
and every finding is REVIEW.

Ported from nixos-configs' check_restatement.py script.
"""
import collections
import difflib
import math
import re

from ..findings import Finding
from ..genregions import REGION
from ..markers import MarkerError, scan
from ..mdcore import fences
from ..mdcore.fences import BODY, OPENER
from ..registry import check
from ..textfile import read_text

NGRAM = 8
HEADING = re.compile(r"^#+\s")
CONTENTS = re.compile(r"^##\s+Contents\s*$")
WORD = re.compile(r"[a-z0-9_]['a-z0-9_.-]*")
SEE = ("the same prose in two docs: keep the fact in one place and point "
       "to it from the other, unless the overlap is by design")
SECTION = re.compile(r"^#{1,6}\s+(.*)$")
TICKED = re.compile(r"`[^`\n]*`")
PARA_WORD = re.compile(r"[a-z][a-z0-9_'-]+")
# Words too common to say what a section is about. tf-idf already gives
# a word in every section no weight; this list keeps the commonest ones
# from deciding a pair of short sections.
STOPWORDS = frozenset("""
a about after all also an and any are as at be because before but by can
do does each else every for from has have how if in into is it its it's
may more must no not of on one only or other so such than that the their
them then there these they this those to under use was were what when
where which while who will with without would you your
""".split())
PARA_FLOOR = 15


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
    """[(word, lineno)] for the lines that are compared: fenced lines, H1
    lines, the Contents block, marked blocks and generated regions are left
    out, because they repeat by design."""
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


def is_sibling_pair(first, second, suffix):
    tail = f"{suffix}.md"
    for condensed, source in ((first, second), (second, first)):
        if (condensed.endswith(tail)
                and condensed[:-len(tail)] + ".md" == source):
            return True
    return False


def overlaps(files, min_words):
    """[(words, (a, b), spans)] for every pair sharing min_words+, most
    first. `files` is {name: [(word, lineno)]}."""
    # Keep one position per shingle per file, its first. Otherwise a
    # passage repeated inside one doc (a footer, a table row) would pair
    # every copy with every copy elsewhere, and the number of pairs would
    # grow with the square of the repeats.
    index = collections.defaultdict(dict)
    for name, tagged in files.items():
        words = [word for word, _ in tagged]
        for position in range(len(words) - NGRAM + 1):
            shingle = tuple(words[position:position + NGRAM])
            index[shingle].setdefault(name, position)
    pairs = collections.defaultdict(list)
    for positions in index.values():
        names = sorted(positions)
        for name_index, name_a in enumerate(names):
            for name_b in names[name_index + 1:]:
                pairs[(name_a, name_b)].append(
                    (positions[name_a], positions[name_b]))
    out = []
    for (name_a, name_b), shared in pairs.items():
        spans = spans_from_shared(shared)
        # Spans can overlap. When one doc repeats part of a passage, the
        # index above records only the first position, so that doc's
        # shingles are not consecutive and each becomes a span of its own.
        # So count the distinct words the spans cover in each doc, and take
        # the smaller count.
        covered_a, covered_b = set(), set()
        for start_a, start_b, count in spans:
            covered_a.update(range(start_a, start_a + count + NGRAM - 1))
            covered_b.update(range(start_b, start_b + count + NGRAM - 1))
        total = min(len(covered_a), len(covered_b))
        if total >= min_words:
            out.append((total, (name_a, name_b), spans))
    out.sort(reverse=True)
    return out


def fenced_blocks(text):
    """[(first body lineno, [line])] for each fenced block outside marked
    blocks and generated regions: its lines stripped, blank ones
    dropped."""
    in_copy = copy_lines(text)
    blocks = []
    current = None
    for lineno, line, kind in fences.scan_lines(text):
        if kind == OPENER:
            current = None if lineno in in_copy else (lineno + 1, [])
            if current is not None:
                blocks.append(current)
        elif kind == BODY and current is not None and line.strip():
            current[1].append(line.strip())
        elif kind not in (OPENER, BODY):
            current = None
    return [block for block in blocks if block[1]]


def matching_lines(lines_a, lines_b):
    """How many lines two fences share in the same order."""
    matcher = difflib.SequenceMatcher(None, lines_a, lines_b,
                                      autojunk=False)
    return sum(block.size for block in matcher.get_matching_blocks())


def code_overlaps(files, min_lines, ratio):
    """[(matched, (a, line_a), (b, line_b), shorter)] for every pair of
    fences in two different docs that pass the thresholds, most first.
    `files` is {name: fenced_blocks(...)}."""
    # Only fences sharing at least one line are compared, so a doc set
    # with many unrelated fences doesn't cost a diff per pair.
    by_line = collections.defaultdict(set)
    fence_list = [(name, start, lines) for name, blocks in files.items()
                  for start, lines in blocks]
    for index, (_, _, lines) in enumerate(fence_list):
        for line in lines:
            by_line[line].add(index)
    candidates = set()
    for indexes in by_line.values():
        ordered = sorted(indexes)
        for position, first in enumerate(ordered):
            for second in ordered[position + 1:]:
                if fence_list[first][0] != fence_list[second][0]:
                    candidates.add((first, second))
    out = []
    for first, second in candidates:
        name_a, start_a, lines_a = fence_list[first]
        name_b, start_b, lines_b = fence_list[second]
        shorter = min(len(lines_a), len(lines_b))
        if shorter < math.ceil(min_lines / 2):
            continue
        matched = matching_lines(lines_a, lines_b)
        if matched >= min_lines or (matched >= ratio * shorter
                                    and matched >= math.ceil(min_lines / 2)):
            out.append((matched, (name_a, start_a), (name_b, start_b),
                        shorter))
    out.sort(key=lambda hit: (-hit[0], hit[1], hit[2]))
    return out


def sections_of(text):
    """[(heading lineno, heading, [word])] for each section under an H2
    to H6 heading, with the same lines left out as words_of leaves out.
    Words are lowercased, backticked spans and stopwords dropped, and a
    plural or -ing/-ed ending trimmed so "loads" and "loaded" match."""
    in_copy = copy_lines(text)
    sections = []
    current = None
    for lineno, line, in_fence in fences.iter_lines(text):
        if in_fence or lineno in in_copy:
            continue
        heading = SECTION.match(line)
        if heading:
            current = None
            if not line.startswith("# ") \
                    and not CONTENTS.match(line):
                current = (lineno, heading.group(1).strip(), [])
                sections.append(current)
            continue
        if current is None:
            continue
        for word in PARA_WORD.findall(TICKED.sub(" ", line.lower())):
            if word not in STOPWORDS:
                current[2].append(stem(word))
    return [section for section in sections
            if len(set(section[2])) >= PARA_FLOOR]


def stem(word):
    for ending in ("ing", "es", "ed", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 4:
            return word[:-len(ending)]
    return word


def paraphrase_overlaps(files, min_similarity):
    """[(similarity, (a, line_a, heading_a), (b, line_b, heading_b))] for
    every pair of sections in two different docs at min_similarity or
    above, most similar first. `files` is {name: sections_of(...)}."""
    sections = [(name, lineno, heading, collections.Counter(words))
                for name, found in files.items()
                for lineno, heading, words in found]
    if not sections:
        return []
    doc_freq = collections.Counter(word for *_, counts in sections
                                   for word in counts)
    total = len(sections)
    vectors = []
    for *_, counts in sections:
        weights = {word: count * math.log(total / doc_freq[word])
                   for word, count in counts.items()}
        norm = math.sqrt(sum(value * value for value in weights.values()))
        vectors.append({word: value / norm for word, value
                        in weights.items()} if norm else {})
    out = []
    for first in range(total):
        for second in range(first + 1, total):
            if sections[first][0] == sections[second][0]:
                continue
            small, large = sorted((vectors[first], vectors[second]), key=len)
            similarity = sum(value * large.get(word, 0.0)
                             for word, value in small.items())
            if similarity >= min_similarity:
                out.append((round(similarity, 2), sections[first][:3],
                            sections[second][:3]))
    out.sort(key=lambda hit: (-hit[0], hit[1], hit[2]))
    return out


@check('restatement', order=170,
       reads={'restatement': ('enable', 'exempt-pairs', 'siblings', 'code',
                              'paraphrase', 'min-words', 'top',
                              'code-min-lines', 'code-ratio',
                              'paraphrase-min'),
              'siblings': ('suffix',)})
def check_restatement(root, cfg):
    settings = cfg.section('restatement')
    if not settings.get('enable'):
        return []
    suffix = cfg.section('siblings').get('suffix', '-for-agents')
    try:
        exempt = [(re.compile(first), re.compile(second))
                  for first, second in settings.get('exempt-pairs', [])]
    except (TypeError, ValueError, re.error) as error:
        return [Finding('BAD CONFIG',
                        str(cfg.source) if cfg.source else 'config',
                        f"[restatement] exempt-pairs must be a list of "
                        f"[regex, regex] pairs: {error}")]

    def held_back(name_a, name_b):
        if not settings.get('siblings') \
                and is_sibling_pair(name_a, name_b, suffix):
            return True
        return any((left.search(name_a) and right.search(name_b))
                   or (left.search(name_b) and right.search(name_a))
                   for left, right in exempt)

    findings = prose_findings(root, cfg, settings, held_back)
    if settings.get('code', True):
        findings += code_findings(root, cfg, settings, held_back)
    if settings.get('paraphrase'):
        findings += paraphrase_findings(root, cfg, settings, held_back)
    return findings


def prose_findings(root, cfg, settings, held_back):
    files = {doc.relative_to(root).as_posix(): words_of(read_text(doc))
             for doc in cfg.scope('docs')}
    hits = [hit for hit in overlaps(files, settings.get('min-words', 12))
            if not held_back(*hit[1])]
    findings = []
    for total, (name_a, name_b), spans in hits[:settings.get('top', 15)]:
        start_a, start_b, shingles = max(spans, key=lambda span: span[2])
        length = shingles + NGRAM - 1
        words = [word for word, _ in files[name_a]]
        text = " ".join(words[start_a:start_a + length])
        # The path points at the longest shared span in `name_a`, as other
        # checks' `path:line` do; the message names where it is in
        # `name_b`.
        findings.append(Finding(
            'RESTATEMENT', f"{name_a}:{files[name_a][start_a][1]}",
            f"~{total} words shared with "
            f"{name_b}:{files[name_b][start_b][1]} "
            f"({len(spans)} span(s), longest {length}w): "
            f"“{text[:100]}”",
            review=True, see=SEE))
    return findings


def code_findings(root, cfg, settings, held_back):
    files = {doc.relative_to(root).as_posix(): fenced_blocks(read_text(doc))
             for doc in cfg.scope('docs')}
    hits = [hit for hit in code_overlaps(
                files, settings.get('code-min-lines', 10),
                settings.get('code-ratio', 0.8))
            if not held_back(hit[1][0], hit[2][0])]
    return [Finding(
        'RESTATEMENT', f"{name_a}:{line_a}",
        f"fenced code: {matched} of {shorter} lines match the fence at "
        f"{name_b}:{line_b}",
        review=True, see=SEE)
        for matched, (name_a, line_a), (name_b, line_b), shorter
        in hits[:settings.get('top', 15)]]


def paraphrase_findings(root, cfg, settings, held_back):
    files = {doc.relative_to(root).as_posix(): sections_of(read_text(doc))
             for doc in cfg.scope('docs')}
    hits = [hit for hit in paraphrase_overlaps(
                files, settings.get('paraphrase-min', 0.45))
            if not held_back(hit[1][0], hit[2][0])]
    return [Finding(
        'RESTATEMENT', f"{name_a}:{line_a}",
        f"paraphrase: section “{heading_a}” uses the same words as "
        f"“{heading_b}” at {name_b}:{line_b} (similarity {similarity:.2f})",
        review=True, see=SEE)
        for similarity, (name_a, line_a, heading_a),
        (name_b, line_b, heading_b) in hits[:settings.get('top', 15)]]
