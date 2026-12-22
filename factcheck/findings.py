"""The Finding model and how findings print.

A finding is a tagged, pathed message. Its leading tag groups it for the
see-advice lines; `review=True` marks a *soft* finding -- heuristic, needs
a human look, and never failing a run on its own (the run prints an
explicit "only REVIEW findings" note rather than passing silently).

Rendering is one line per finding, `TAG<pad> path: message`, REVIEW
findings rendered as `REVIEW   path: message` so `grep -v '^REVIEW'`
separates hard from soft in downstream tooling. The CLI rewrites the
files a finding names relative to the repository root before it
prints (`cli._repo_relative`).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    """One problem a check reports.

    `tag` is a short upper-case label for the kind of problem, such as
    `BROKEN LINK`; `path` is the file it is in, with `:line` appended when
    the check has a line number; `message` says what is wrong.
    `review=True` makes it a REVIEW finding: printed with `REVIEW` in
    place of the tag, and never failing a run. `see`, when set, is advice
    the runner prints after all findings, once per distinct advice text,
    on a line listing every tag that carries it (`see_lines`). `sep` is the text printed between the tag and the
    path, for a check that pads its tags into a column."""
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


def see_lines(findings):
    """One `-> TAG / TAG: see <advice>` line per distinct piece of see
    advice carried by the findings, in first-seen order, listing every tag
    that carries it. The runner prints these after the findings, so a
    finding says where to go without every line repeating it. Findings
    with no advice add no line."""
    by_advice = {}
    for finding in findings:
        if not finding.see:
            continue
        tags = by_advice.setdefault(finding.see, [])
        if finding.tag not in tags:
            tags.append(finding.tag)
    return [f"  -> {' / '.join(tags)}: see {advice}"
            for advice, tags in by_advice.items()]
