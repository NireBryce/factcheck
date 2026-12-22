"""skills: every "skill `name`" / "`name` skill" mention in the docs scope
against real skill directories -- same shape and motivation as `recipes`,
for a skill rename instead of a recipe rename. Plain "the `name`" is
not matched: most backtick tokens in prose are code
identifiers, and the word "skill" right next to the backticks is what
distinguishes a skill mention from one."""
import re

from ..findings import Finding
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
        for match in SKILL_MENTION.finditer(read_text(path)):
            name = match.group(1) or match.group(2)
            if name not in real:
                findings.append(Finding(
                    'UNKNOWN SKILL', str(path),
                    f"'{name}' {unknown_skill_where(name, dirs)}", see=SEE))
    return findings
