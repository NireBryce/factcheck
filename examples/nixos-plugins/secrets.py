"""secrets: a prose enrollment claim (".sops.yaml ... enrolls `host`,
`host`, ...") against the enrollment file's actual key anchors.

An enrollment sentence never names a host to say that it is not enrolled,
so a host that is in only one of the two lists is a hard finding.

Config (`[secrets]`):

    [secrets]
    file = "flake/modules/general-config/system/secrets/.sops.yaml"
    name-prefix = "nire-"        # both the anchors (&<name>) and the
                                 # backticked tokens counted as claims
    claim = 'enrolls\\s+(.*?)—'  # em-dash terminator; re.S crosses the
                                 # markdown line-wrap inside the claim
"""
import re

from factcheck.checks.recipes import COMMENT
from factcheck.findings import Finding
from factcheck.registry import check

DEFAULT_CLAIM = r'enrolls\s+(.*?)—'


@check('secrets', order=60)
def check_secrets(root, cfg):
    settings = cfg.section('secrets')
    rel = settings.get(
        'file', 'flake/modules/general-config/system/secrets/.sops.yaml')
    prefix = settings.get('name-prefix', 'nire-')
    claim_rx = re.compile(settings.get('claim', DEFAULT_CLAIM), re.S)
    token_rx = re.compile(r'`(' + re.escape(prefix) + r'[\w-]+)`')

    secrets_file = root / rel
    actual = set(re.findall(r'&(' + re.escape(prefix) + r'[\w-]+)',
                            COMMENT.sub('', secrets_file.read_text())))
    findings = []
    for path in cfg.scope('docs'):
        for match in claim_rx.finditer(path.read_text()):
            claimed = set(token_rx.findall(match.group(1)))
            if not claimed:
                continue  # a sentence that uses "enrolls" for something else
            for host in sorted(actual - claimed):
                findings.append(Finding(
                    'MISSING', str(path),
                    f"{secrets_file.name} enrolls '{host}' but the enrolls "
                    f"claim doesn't name it"))
            for host in sorted(claimed - actual):
                findings.append(Finding(
                    'EXTRA', str(path),
                    f"the enrolls claim names '{host}' but "
                    f"{secrets_file.name} doesn't enroll it", sep='    '))
    return findings
