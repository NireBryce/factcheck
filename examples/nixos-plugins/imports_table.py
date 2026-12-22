"""Checks which hosts import a category: a category's "Imported by" prose
and its Index-table cell must name every host that actually imports the
category, and a host named there must actually import it (or be phrased as
an exclusion).

It is a plugin because it depends on one repo's conventions: the directory
of category pages, the "Imported by" heading and the columns of the Index
table. `[imports]` configures it.

Prose often names a host to say that it does not import the category, so a
mention is reported only when its own clause has no word that excludes the
host or says it imports indirectly. On nixos-configs, reporting every
mention gave 25 findings, all on correct prose. A clause ends at
punctuation, a blank line or a table pipe. A newline does not end one,
because the docs wrap long lines.
"""
import re

from factcheck.checks.counts import NUMWORD
from factcheck.findings import Finding
from factcheck.registry import check

import tree

SEE = ("an import list the tree stopped agreeing with: re-read the page "
       "against the host's actual includes")

EXCLUSION_CUE = re.compile(
    r"\b(?:not|never|neither|nor|without|exclude[sd]?|excluded|absent|"
    r"absence)\b", re.I)
INDIRECT_CUE = re.compile(r"\bvia\b", re.I)
_CLAUSE_SPLIT = re.compile(r'(?:[.;]\s+|\n\s*\n|\|)')
IMPORTED_BY_HEADING = re.compile(r'^##\s+Imported by\s*$', re.M)
NEXT_HEADING = re.compile(r'^##\s+', re.M)
INDEX_HEADING = re.compile(r'^##\s+Index\s*$', re.M)
# One Index table row: `| [name](link) | dir | class | imported-by |`. The
# name comes from the link text, not its target, because a row may link the
# category's nested index page instead of its own page.
INDEX_ROW = re.compile(
    r'^\|\s*\[(?P<name>[\w-]+)\]\([^)]*\)\s*\|(?P<dir>[^|]*)\|'
    r'(?P<cls>[^|]*)\|(?P<imp>[^|]*)\|\s*$', re.M)


def _blanket_phrase(count, tail):
    """A regex for 'all four hosts' or 'All three NixOS hosts', which a
    page may write instead of naming every host. The number must equal the
    roster's count, so after someone adds a host the old phrase no longer
    matches and the unnamed hosts are reported."""
    spelled = [word for word, number in NUMWORD.items()
               if number == count] + [str(count)]
    return re.compile(rf'\ball\s+(?:{"|".join(spelled)})\s+{tail}\b', re.I)


def _clauses_mentioning(section, host):
    return [clause for clause in _CLAUSE_SPLIT.split(section)
            if host in clause]


def imported_by_findings(where, category, hosts, section, shorts, nixos,
                         class_label='NixOS'):
    """Findings for one "Imported by" text, from a page section or a table
    cell. A phrase such as "all four hosts" covers those hosts, and every
    other importer must be named. A named host that does not import the
    category is a REVIEW, unless its clause says so."""
    findings = []
    covered = set()
    if _blanket_phrase(len(nixos), class_label + r'\s+hosts').search(section):
        covered |= nixos
    if _blanket_phrase(len(shorts), r'hosts').search(section):
        covered |= set(shorts)
    for host in hosts - covered:
        if host not in section:
            findings.append(Finding(
                'MISSING', str(where),
                f"'{category}' is imported by '{host}' but the host isn't "
                f"named in Imported by", see=SEE))
    for host in shorts:
        if host not in hosts:
            for clause in _clauses_mentioning(section, host):
                if EXCLUSION_CUE.search(clause) or INDIRECT_CUE.search(clause):
                    continue
                findings.append(Finding(
                    'REVIEW', str(where),
                    f"'{host}' is named in Imported by but does not actually "
                    f"import '{category}' -- confirm this is phrased as an "
                    f"exclusion, not a stale inclusion", review=True))
                break
    return findings


def _settings(cfg):
    section = cfg.section('imports')
    return {
        'pages': section.get('pages-dir', 'wiki/config-structure/categories'),
        'class_label': section.get('class-label', 'NixOS'),
        'index': section.get('index-page',
                             'wiki/config-structure/categories/00-INDEX.md'),
    }


def _by_category(root, categories):
    imports = tree.host_imports(root, categories, tree.roster(root)[0])
    by_category = {}
    for host, names in imports.items():
        for name in names:
            by_category.setdefault(name, set()).add(host)
    return by_category


@check('imports', order=10)
def check_imports(root, cfg):
    st = _settings(cfg)
    categories = tree.find_categories(root)
    by_category = _by_category(root, categories)
    shorts, nixos = tree.roster(root)
    pages = root / st['pages']
    suffix = cfg.section('siblings').get('suffix', '-for-agents')
    findings = []
    for category, hosts in sorted(by_category.items()):
        page = pages / f'{category}.md'
        if not page.exists():
            continue  # no page to check this category against
        # The `-for-agents` sibling may carry its own "Imported by" -- both
        # copies are checked, and a missing heading is a finding only when
        # both lack it.
        sib = pages / f'{category}{suffix}.md'
        checked = False
        for candidate in (page, sib):
            if not candidate.exists():
                continue
            text = candidate.read_text()
            heading = IMPORTED_BY_HEADING.search(text)
            if not heading:
                continue
            checked = True
            rest = text[heading.end():]
            end = NEXT_HEADING.search(rest)
            section = rest[:end.start()] if end else rest
            findings += imported_by_findings(
                candidate, category, hosts, section, shorts, nixos,
                st['class_label'])
        if not checked:
            findings.append(Finding(
                "NO 'Imported by' SECTION", str(page),
                f"(nor {sib.name})" if sib.exists() else "", see=SEE))
    return findings


@check('table', order=20)
def check_table(root, cfg):
    """The Imported by cells of the categories index page's tables. That
    column is hand-written; the others are generated."""
    st = _settings(cfg)
    categories = tree.find_categories(root)
    by_category = _by_category(root, categories)
    shorts, nixos = tree.roster(root)

    index_page = root / st['index']
    text = index_page.read_text()
    heading = INDEX_HEADING.search(text)
    if not heading:
        return [Finding("NO 'Index' SECTION", str(index_page), "")]
    rest = text[heading.end():]
    end = NEXT_HEADING.search(rest)
    section = rest[:end.start()] if end else rest
    findings = []
    for row in INDEX_ROW.finditer(section):
        name = row.group('name')
        if name not in categories:
            continue  # the header or separator row
        findings += imported_by_findings(
            f"{index_page} row for '{name}'", name,
            by_category.get(name, set()), row.group('imp'), shorts, nixos,
            st['class_label'])
    return findings
