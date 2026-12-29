"""required-portals: every file of a scope carries a named text portal,
near its top.

The `portals` check keeps each copy of a portal identical to the
library file, but it does not report a file that has no copy. This check
does, for portals that must be on every page of a set, such as this
repository's notice that an LLM wrote the page.

    [required-portals.llm-notice]
    scope = "llm-notice"            # the files that must carry the portal
    above = ['^_Last modified: ']   # lines allowed above it, as regexes

The portal is `<!-- block:llm-notice -->` ... `<!-- /block:llm-notice -->`
(factcheck/markers.py). A file of the scope without it is MISSING PORTAL.
Its start marker must come before any other text: only blank lines, the
page's `# ` title and lines matching an `above` pattern may precede it,
or the finding is PORTAL POSITION. The scope is an ordinary `[scopes]`
entry, so `<scope>-exclude` and symlink skipping work as for any check.
A scope that matches no file is a finding, because a wrong glob would
otherwise turn the check off with no message. Fixture tests:
tests/test_required_portals.py.
"""
import re

from factcheck.findings import Finding
from factcheck.markers import MarkerError, scan
from factcheck.registry import check
from factcheck.textfile import read_text, split_lines

SEE = ("copy the portal's markers and text from the portal library to the "
       "top of the page, then run `factcheck fix-portals <page>`")


def _problem(path, name, above):
    """A finding for `path`, or None when the portal is present and on top."""
    text = read_text(path)
    try:
        portals = scan(text)
    except MarkerError as error:
        return Finding('MISSING PORTAL', str(path), f"portal {name!r}: {error}",
                       see=SEE)
    if name not in portals:
        return Finding('MISSING PORTAL', str(path),
                       f"no portal {name!r}; every file of this scope "
                       f"carries it", see=SEE)
    start_line = portals[name][0] - 1
    for number, line in enumerate(split_lines(text)[:start_line - 1], 1):
        allowed = (not line.strip() or line.startswith('# ')
                   or any(pattern.search(line) for pattern in above))
        if not allowed:
            return Finding('PORTAL POSITION', f'{path}:{number}',
                           f"text above portal {name!r}, which opens the "
                           f"page", see=SEE)
    return None


@check('required-portals', reads={'required-portals': ('*',)})
def check_required_portals(root, cfg):
    findings = []
    for name, settings in sorted(cfg.section('required-portals').items()):
        scope = settings.get('scope') if isinstance(settings, dict) else None
        if not scope:
            findings.append(Finding(
                'REQUIRED PORTALS CONFIG', str(cfg.source or root),
                f"[required-portals.{name}] needs a scope"))
            continue
        above = [re.compile(pattern) for pattern in settings.get('above', [])]
        files = cfg.scope(scope)
        if not files:
            findings.append(Finding(
                'REQUIRED PORTALS CONFIG', str(cfg.source or root),
                f"scope {scope!r} for portal {name!r} matches no file"))
        for path in files:
            problem = _problem(path, name, above)
            if problem:
                findings.append(problem)
    return findings
