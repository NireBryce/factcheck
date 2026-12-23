"""skills: every "skill `name`" / "`name` skill" mention in the docs scope
names a skill directory that exists. Renaming a skill leaves the old name
in the docs, and this check reports it. A backticked name without the word
"skill" next to it is not read, because most backticked words in prose are
code identifiers."""
import re

from ..findings import Finding, at_line
from ..registry import check
from ..textfile import read_text

SKILL_MENTION = re.compile(r'[Ss]kill `([a-zA-Z][\w-]*)`|`([a-zA-Z][\w-]*)` skill\b')

SEE = "a rename left a reference behind: fix the doc or rename the skill back"


def skill_dirs(root, cfg):
    """({skill name: directory}, the configured `[skills] dirs`); shared
    with the checks that resolve a skill name (`lessons-index` in table
    shape)."""
    dirs = cfg.section('skills').get('dirs', ['.agents/skills'])
    real = {}
    for name in dirs:
        sd = root / name
        if sd.is_dir():
            real.update({entry.name: entry for entry in sd.iterdir()
                         if entry.is_dir()})
    return real, dirs


def unknown_skill_where(name, dirs):
    """Where an unknown skill's directory was looked for, for the
    finding's text; shared with `skill-files`."""
    if len(dirs) == 1:
        return f"has no {dirs[0].rstrip('/')}/{name}/ directory"
    return f"names no directory under {', '.join(dirs)}"


@check('skills', order=40,
       reads={'skills': ('dirs',)})
def check_skills(root, cfg):
    real, dirs = skill_dirs(root, cfg)

    findings = []
    for path in cfg.scope('docs'):
        text = read_text(path)
        for match in SKILL_MENTION.finditer(text):
            name = match.group(1) or match.group(2)
            if name not in real:
                findings.append(Finding(
                    'UNKNOWN SKILL', at_line(path, text, match.start()),
                    f"'{name}' {unknown_skill_where(name, dirs)}", see=SEE))
    return findings
