"""Example factcheck plugin: reports each match of a configured pattern in
the docs scope. It is about the smallest check that is useful for one repo:
a pattern to look for and a tag to report it under.

Register it by listing the file in the target repo's .agents/factcheck:

    [plugins]
    load = ["plugins/example/pending-decisions.py"]

    [pending-decisions]
    pattern = 'DECISION-PENDING'

The file holds a few constants and one function. The `@check` decorator
makes the function a subcommand and part of `factcheck check`, and its
`needs` argument can name an external tool the check requires.
"""
import re

from factcheck.findings import Finding
from factcheck.registry import check


@check('pending-decisions', reads={'pending-decisions': ('pattern',)})
def check_pending_decisions(root, cfg):
    pattern = cfg.section('pending-decisions').get('pattern')
    if not pattern:
        return []  # with no pattern set, the check reports nothing
    rx = re.compile(pattern)
    findings = []
    for path in cfg.scope('docs'):
        for match in rx.finditer(path.read_text()):
            findings.append(Finding(
                'PENDING DECISION', str(path),
                f"'{match.group(0)}' marks an undecided claim -- resolve it "
                f"or drop the marker"))
    return findings
