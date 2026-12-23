"""The checks tables in factcheck's book, as generated regions.

The rows are the registry, in run order. `checks-table`, in
`book/src/checks.md`, lists the checks every run includes, then the
fixers; `bundled-table`, in `book/src/bundled-plugins.md`, lists the
bundled plugins (`factcheck.bundled`), which run only where a config
turns them on. Checks and fixers registered by a plugin (this repo's own, such as the wiki's
`concepts`) are left out: the tables document what factcheck ships, and
plugins.load names each plugin's module `factcheck_plugin_<stem>`. A
check that registers without a row gets one with empty hand-written
cells, which the `generated` check reports until someone describes it; a
check that is removed loses its row. The two prose columns, a one-sentence
summary and the settings the check reads, are hand-written and kept per
row.

Each name links to `#<name>`, the anchor of the check's `##` section on
the same page (headed with the backticked name), so the `anchors` check
fails until a new check has one. A check whose section is on another
page, such as `pins`, is listed in `ELSEWHERE`.

Loaded through .agents/factcheck's `[plugins]`, so it applies to this repo
only: a consumer's run never sees it. Regenerate with
`factcheck fix-generated book/src/checks.md book/src/bundled-plugins.md`.
"""
from factcheck import fixers, genregions, registry

KEY = 'check'
HAND = ['what it checks', 'settings it reads']


PLUGIN_MODULE = 'factcheck_plugin_'
# {check: link target}, for a check described outside its table's page.
ELSEWHERE = {'pins': 'blocks-mirrors-pins.md#pins'}


def cell(name):
    """The key cell: the check's name, linked to its section."""
    return f"[`{name}`]({ELSEWHERE.get(name, '#' + name)})"


def shipped():
    """(name, Check) for every check factcheck itself registers."""
    return [(name, entry) for name, entry in registry.registered()
            if not entry.fn.__module__.startswith(PLUGIN_MODULE)]


def core_rows(root):
    for name, entry in shipped():
        if not entry.bundled:
            yield name, {KEY: cell(name)}
    for name, function in sorted(fixers.FIXERS.items()):
        if not function.__module__.startswith(PLUGIN_MODULE):
            yield name, {KEY: cell(name)}


def bundled_rows(root):
    for name, entry in shipped():
        if entry.bundled:
            yield name, {KEY: cell(name)}


genregions.register(genregions.Region(
    name='checks-table', page='book/src/checks.md',
    source='the check and fixer registries',
    headers=[KEY, *HAND], key=KEY, hand=HAND, rows_fn=core_rows))
genregions.register(genregions.Region(
    name='bundled-table', page='book/src/bundled-plugins.md',
    source='the check registry',
    headers=[KEY, *HAND], key=KEY, hand=HAND, rows_fn=bundled_rows))
