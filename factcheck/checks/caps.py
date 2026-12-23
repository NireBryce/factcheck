"""caps: a page stays under a word limit set for it.

Some pages have to stay short: an index that readers scan, or a page whose
oldest entries move elsewhere when it fills up. This check reports a named
page that goes over its limit:

    [caps]
    "docs/00-INDEX.md" = 1500
    "docs/recent.md" = { words = "siblings.required-words", fix = "just rotate" }

Each key is a glob (the config's glob language) matched against the pages
in scope `pages`. A value is a word limit: a number, or a string naming
another setting as `section.key` (split at the first dot, so the section
name has none). In the second form, changing the other setting changes the
cap. The table form adds `fix`, a command string the finding names.

Words are counted as `wc -w` counts them, the same count `siblings` uses,
so the two checks agree about a page's length.

Findings, all hard:
- **OVER CAP**: a page over its limit.
- **CAP CONFIG**: a value that is neither a positive number nor a
  `section.key` set to one, a `fix` that isn't a string, a `[caps]` that
  isn't a table, or a glob that matches no page. Without that last case, a
  typo in a path would turn the cap off with no message.
"""
from ..findings import Finding
from ..globs import glob_regex
from ..registry import check

SEE = ("trim the page or move content out of it; the cap's `fix` command, "
       "when it has one, says how this repo does it")


def words(text):
    """The word count `wc -w` gives, which `siblings` uses too."""
    return len(text.split())


def resolve_limit(cfg, value):
    """(limit, label) for a cap value, or (None, error message)."""
    if isinstance(value, bool):
        return None, f'{value!r} is not a word count'
    if isinstance(value, int):
        if value < 1:
            return None, f'{value} is not a positive word count'
        return value, f'{value}-word cap'
    if isinstance(value, str):
        section, _, key = value.partition('.')
        table = cfg.section(section)
        setting = table.get(key) if key and isinstance(table, dict) else None
        if (isinstance(setting, int) and not isinstance(setting, bool)
                and setting >= 1):
            return setting, f'{setting}-word cap from `{value}`'
        return None, (f'names `{value}`, which is not set to a positive '
                      'number in this config')
    return None, f'{value!r} is not a word count or a `section.key` name'


@check('caps', order=145,
       reads={'caps': ('*',)})
def check_caps(root, cfg):
    findings = []
    pages = [(path.relative_to(root).as_posix(), path)
             for path in cfg.scope('pages')]
    caps = cfg.section('caps')
    if not isinstance(caps, dict):
        return [Finding('CAP CONFIG', 'caps',
                        f'[caps] must be a table of glob = limit, '
                        f'got {caps!r}')]
    for pattern, value in caps.items():
        fix = None
        if isinstance(value, dict):
            fix = value.get('fix')
            value = value.get('words')
            if fix is not None and not isinstance(fix, str):
                findings.append(Finding(
                    'CAP CONFIG', pattern,
                    f'`fix` must be a command string, got {fix!r}'))
                continue
        limit, label = resolve_limit(cfg, value)
        if limit is None:
            findings.append(Finding('CAP CONFIG', pattern, label))
            continue
        regex = glob_regex(pattern)
        matched = [(rel, path) for rel, path in pages if regex.match(rel)]
        if not matched:
            findings.append(Finding(
                'CAP CONFIG', pattern,
                'matches no page in scope `pages`; a cap on nothing never '
                'fails'))
            continue
        for rel, path in matched:
            count = words(path.read_text(errors='replace'))
            if count > limit:
                message = f'{count} words, over its {label}'
                if fix:
                    message += f' -- run `{fix}`'
                findings.append(Finding('OVER CAP', rel, message, see=SEE))
    return findings
