"""required-blocks: every file of a scope carries a named marked block,
near its top.

The `blocks` check keeps each copy of a library block identical to the
library file, but it does not report a file that has no copy. This check
does, for blocks that must be on every page of a set, such as this
repository's notice that an LLM wrote the page.

    [required-blocks.llm-notice]
    scope = "llm-notice"            # the files that must carry the block
    above = ['^_Last modified: ']   # lines allowed above it, as regexes

The block is `<!-- block:llm-notice -->` ... `<!-- /block:llm-notice -->`
(factcheck/markers.py). A file of the scope without it is MISSING BLOCK.
Its start marker must come before any other text: only blank lines, the
page's `# ` title and lines matching an `above` pattern may precede it,
or the finding is BLOCK POSITION. The scope is an ordinary `[scopes]`
entry, so `<scope>-exclude` and symlink skipping work as for any check.
A scope that matches no file is a finding, because a wrong glob would
otherwise turn the check off with no message. Fixture tests:
tests/test_required_blocks.py.
"""
import re

from factcheck.findings import Finding
from factcheck.markers import MarkerError, scan
from factcheck.registry import check
from factcheck.textfile import read_text, split_lines

SEE = ("copy the block's markers and text from the block library to the "
       "top of the page, then run `factcheck fix-blocks <page>`")


def _problem(path, name, above):
    """A finding for `path`, or None when the block is present and on top."""
    text = read_text(path)
    try:
        blocks = scan(text)
    except MarkerError as error:
        return Finding('MISSING BLOCK', str(path), f"block {name!r}: {error}",
                       see=SEE)
    if name not in blocks:
        return Finding('MISSING BLOCK', str(path),
                       f"no block {name!r}; every file of this scope "
                       f"carries it", see=SEE)
    start_line = blocks[name][0] - 1
    for number, line in enumerate(split_lines(text)[:start_line - 1], 1):
        allowed = (not line.strip() or line.startswith('# ')
                   or any(pattern.search(line) for pattern in above))
        if not allowed:
            return Finding('BLOCK POSITION', f'{path}:{number}',
                           f"text above block {name!r}, which opens the "
                           f"page", see=SEE)
    return None


@check('required-blocks', reads={'required-blocks': ('*',)})
def check_required_blocks(root, cfg):
    findings = []
    for name, settings in sorted(cfg.section('required-blocks').items()):
        scope = settings.get('scope') if isinstance(settings, dict) else None
        if not scope:
            findings.append(Finding(
                'REQUIRED BLOCKS CONFIG', str(cfg.source or root),
                f"[required-blocks.{name}] needs a scope"))
            continue
        above = [re.compile(pattern) for pattern in settings.get('above', [])]
        files = cfg.scope(scope)
        if not files:
            findings.append(Finding(
                'REQUIRED BLOCKS CONFIG', str(cfg.source or root),
                f"scope {scope!r} for block {name!r} matches no file"))
        for path in files:
            problem = _problem(path, name, above)
            if problem:
                findings.append(problem)
    return findings
