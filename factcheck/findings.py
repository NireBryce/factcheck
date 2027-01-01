"""The Finding model and how findings print.

A finding is a message with a tag and a path. `review=True` marks a finding
the check can't be sure of, which a reader has to judge. By itself it does
not fail a run: a run with only REVIEW findings says so and exits 0, unless
`--fail-on-review` was passed.

`str(finding)` is one line: its tag, its path, then its message. A
REVIEW finding prints `REVIEW` in place of the tag, so `grep -v '^REVIEW'`
leaves only the hard ones. The CLI rewrites the files a finding names
relative to the repository root before it prints (`cli._repo_relative`), and
`factcheck/report.py` lays out a run's findings.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    """One problem a check reports.

    `tag` is a short upper-case label for the kind of problem, such as
    `BROKEN LINK`; `path` is the file it is in, with `:line` appended when
    the check has a line number; `message` says what is wrong.
    `review=True` makes it a REVIEW finding: printed with `REVIEW` in
    place of the tag, and not failing a run by itself. `see`, when set, is advice
    the runner prints after all findings, once per distinct advice text,
    on a line listing every tag that carries it (`see_lines`). `sep` is the
    text printed between the tag and the path, for a check that aligns its
    tags in a column."""
    tag: str
    path: str
    message: str
    review: bool = False
    see: str | None = None
    sep: str = '  '

    def __str__(self):
        if self.review:
            return f"REVIEW   {self.path}: {self.message}"
        return f"{self.tag}{self.sep}{self.path}: {self.message}"


def at_line(path, text, offset):
    """`path:line` for the character at `offset` in `text`, for the `path`
    of a finding about a regex match in the file."""
    return f"{path}:{text.count(chr(10), 0, offset) + 1}"


def advice_by_text(findings):
    """{advice: [tag]} for the `see` advice the findings carry, in the order
    it first appears, with every tag that carries it."""
    by_advice = {}
    for finding in findings:
        if not finding.see:
            continue
        tags = by_advice.setdefault(finding.see, [])
        if str(finding.tag) not in tags:
            tags.append(str(finding.tag))
    return by_advice


def see_lines(findings):
    """One `-> TAG / TAG: see <advice>` line per distinct piece of see
    advice carried by the findings, in first-seen order, listing every tag
    that carries it. The runner prints these after the findings, so a
    finding says where to go without every line repeating it. Findings
    with no advice add no line."""
    return [f"  -> {' / '.join(tags)}: see {advice}"
            for advice, tags in advice_by_text(findings).items()]
