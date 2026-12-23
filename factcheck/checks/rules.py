"""rules: path-scoped rule files (`[rules] dir`, default `.agents/rules`).

An agent harness (a tool such as Claude Code that runs a coding agent)
loads a rule file only when the agent reads a file matching one of its
globs. Each rule must open with frontmatter whose only field is `paths:`,
a non-empty list of quoted globs; harnesses ignore any other field
without saying so. Every glob must match at least one git-tracked file,
because a glob that matches nothing means the rule never loads. The
pointer file (`[rules] pointer`, default AGENTS.md) must name each rule,
because a harness without rule support reads only that file. Every
finding is hard."""
import re

from ..config import without_symlinks
from ..findings import Finding
from ..globs import glob_regex
from ..gitfiles import tracked_files
from ..registry import check
from ..textfile import read_text, split_lines

# A rule's frontmatter: `---\n...\n---\n` at the start of the file. No
# other form is accepted.
RULE_FRONTMATTER = re.compile(r'\A---\n(.*?)\n---\n', re.S)
# A `paths:` item: `  - "glob"`, nothing else.
RULE_PATH_ITEM = re.compile(r'^\s+-\s+"([^"]+)"\s*$')

SEE = ("a rule that never loads protects nothing: fix the frontmatter or "
       "the glob, and name the file in the pointer doc")


def rule_files(root, rules_dir):
    """`<rules_dir>/**/*.md`, sorted, or [] when the directory is missing,
    which means the repo has no path-scoped rules."""
    rules_path = root / rules_dir
    return (without_symlinks(rules_path.rglob('*.md'), rules_path)
            if rules_path.is_dir() else [])


def rule_globs(root, rules_dir):
    """{path relative to rules_dir: [globs]}, read without checking the
    format; the `rules` check reports malformed frontmatter. Nothing in
    factcheck or its tests calls this."""
    out = {}
    base = root / rules_dir
    for path in rule_files(root, rules_dir):
        frontmatter = RULE_FRONTMATTER.match(read_text(path))
        lines = split_lines(frontmatter.group(1)) if frontmatter else []
        out[path.relative_to(base).as_posix()] = [
            item.group(1) for item in map(RULE_PATH_ITEM.match, lines)
            if item]
    return out


@check('rules', order=160,
       reads={'rules': ('dir', 'pointer')})
def check_rules(root, cfg):
    settings = cfg.section('rules')
    rules_dir = settings.get('dir', '.agents/rules')
    pointer = settings.get('pointer', 'AGENTS.md')
    findings = []
    rules = rule_files(root, rules_dir)
    if not rules:
        return findings
    tracked = tracked_files(root)
    # A missing pointer file is one finding, not one per rule, because
    # every rule is unlisted for the same reason.
    pointer_path = root / pointer
    if pointer_path.is_file():
        pointer_text = read_text(pointer_path)
    else:
        pointer_text = None
        findings.append(Finding(
            'MISSING POINTER', pointer,
            f"no such file -- the rules under {rules_dir} are named "
            f"nowhere a harness without rule support would read", see=SEE))
    for path in rules:
        rel = path.relative_to(root).as_posix()
        if pointer_text is not None and rel not in pointer_text:
            findings.append(Finding(
                'UNLISTED RULE', rel,
                f"{pointer} does not name it -- harnesses without rule "
                f"support would never see it", see=SEE))
        frontmatter = RULE_FRONTMATTER.match(read_text(path))
        if not frontmatter:
            findings.append(Finding(
                'RULE FRONTMATTER', rel,
                "no leading --- frontmatter block -- without `paths:` it "
                "loads in every session", see=SEE))
            continue
        # Numbered from 2, after the opening `---`.
        lines = [(number, line) for number, line
                 in enumerate(split_lines(frontmatter.group(1)), 2)
                 if line.strip()]
        if not lines or lines[0][1].rstrip() != 'paths:':
            findings.append(Finding(
                'RULE FRONTMATTER', rel,
                "frontmatter must be `paths:` followed by a list of quoted "
                "globs", see=SEE))
            continue
        globs = []
        for number, line in lines[1:]:
            item = RULE_PATH_ITEM.match(line)
            if not item:
                findings.append(Finding(
                    'RULE FRONTMATTER', f'{rel}:{number}',
                    f"unexpected line {line!r} -- `paths` is the only field "
                    f'harnesses read, as `  - "glob"` items', see=SEE))
                continue
            globs.append((number, item.group(1)))
        if not globs:
            findings.append(Finding(
                'RULE FRONTMATTER', rel, "`paths:` is empty", see=SEE))
        for number, glob in globs:
            glob_rx = glob_regex(glob)
            if not any(glob_rx.match(tracked_path)
                       for tracked_path in tracked):
                findings.append(Finding(
                    'DEAD RULE GLOB', f'{rel}:{number}',
                    f"{glob!r} matches no tracked file -- the rule would "
                    f"never load", see=SEE))
    return findings
