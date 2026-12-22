"""factcheck's own README checks tables, as generated regions.

The rows are the registry, in run order. `checks-table` lists the checks
every run includes, then the fixers; `bundled-table` lists the bundled
plugins (`factcheck.bundled`), which run only where a config turns them
on. Checks registered by a plugin (this repo's own, such as the wiki's
`concepts`) are left out: the tables document what factcheck ships, and
plugins.load names each plugin's module `factcheck_plugin_<stem>`. A
check that registers without a row gets one with empty hand-written
cells, which the `generated` check reports until someone describes it; a
check that is removed loses its row. The two prose columns, a one-sentence
summary and the settings the check reads, are hand-written and kept per
row.

Each name links to `#<name>`, the anchor of the check's `###`
subsection (headed with the backticked name), so the `anchors` check
fails until a new check has one.
`pins` has no subsection: its link lands on the README's own `## Pins`,
which comes first with that anchor. A future check named after another
README heading would link to that heading in the same way, and
`anchors` would not notice.

Loaded through .agents/factcheck's `[plugins]`, so it applies to this repo
only: a consumer's run never sees it. Regenerate with
`factcheck fix-generated README.md`.
"""
from factcheck import fixers, genregions, registry

KEY = 'check'
HAND = ['what it checks', 'settings it reads']


PLUGIN_MODULE = 'factcheck_plugin_'


def cell(name):
    """The key cell: the check's name, linked to its subsection."""
    return f'[`{name}`](#{name})'


def shipped():
    """(name, Check) for every check factcheck itself registers."""
    return [(name, entry) for name, entry in registry.registered()
            if not entry.fn.__module__.startswith(PLUGIN_MODULE)]


def core_rows(root):
    for name, entry in shipped():
        if not entry.bundled:
            yield name, {KEY: cell(name)}
    for name in sorted(fixers.FIXERS):
        yield name, {KEY: cell(name)}


def bundled_rows(root):
    for name, entry in shipped():
        if entry.bundled:
            yield name, {KEY: cell(name)}


genregions.register(genregions.Region(
    name='checks-table', page='README.md',
    source='the check and fixer registries',
    headers=[KEY, *HAND], key=KEY, hand=HAND, rows_fn=core_rows))
genregions.register(genregions.Region(
    name='bundled-table', page='README.md',
    source='the check registry',
    headers=[KEY, *HAND], key=KEY, hand=HAND, rows_fn=bundled_rows))
