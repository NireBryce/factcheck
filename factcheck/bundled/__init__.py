"""Bundled plugins: checks that ship with factcheck but are off unless a
repo's config turns them on by name:

    [plugins]
    bundled = ["contents", "dates", "siblings"]

Each enforces one way of keeping docs rather than a fact every repo
shares: a `## Contents` block on every page, a `_Last modified:` line, a
condensed `-for-agents` sibling, a numbered lessons index, citations of
lessons that left that index (`history`), no kaomoji in committed text.
They are off by default because a repo that keeps docs another way would
get a finding on most of its pages.

Every module here registers its checks on import, like the built-ins,
and `registry.Check.bundled` marks them by their module, so importing
this package is safe: nothing here runs until the config lists it.
`fix-contents`, the fixer that lives with the `contents` check, is always
available, because a fixer only rewrites the files it is given.
"""
from . import contents, dates, history, lessons, no_faces, siblings  # noqa: F401

# The config keys a bundled plugin reads, by check name. A config that
# sets one while the plugin is off has most likely lost (or never gained)
# its `[plugins] bundled` line, and the run would silently stop checking
# what the config describes; `plugins.check_bundled` makes that an error.
# A key some other check also reads is listed in ALSO_READ_BY, and one a
# built-in always reads is left out (`[siblings] required-words`, which a
# `caps` limit can name).
OWN_KEYS = {
    'contents': ('contents', ('exempt', 'min-headings')),
    'dates': ('dates', ('exempt', 'scopes', 'line')),
    'siblings': ('siblings', ('budget', 'fold-heading', 'exempt', 'suffix')),
    'lessons-index': ('lessons', ('page', 'dir', 'exempt', 'fields',
                                  'marker', 'shape', 'columns',
                                  'rule-column', 'home-column',
                                  'min-overlap')),
    'history': ('history', ('enable',)),
    'no-faces': ('no-faces', ('exempt', 'glyphs', 'ascii-faces',
                              'allow-marker')),
}
# (section, key) -> the other checks that read it. A reader is a bundled
# plugin's name, on when the config turns it on, or a (built-in check,
# setting) pair, on when that setting in the built-in's section is true.
# An owned key set while its owner is off is still fine while any reader
# here is on. tests/test_bundled.py fails when a module reads an owned
# section without being listed here.
ALSO_READ_BY = {
    ('dates', 'line'): ('contents', 'siblings', ('drift', 'enable'),
                        ('skill-files', 'last-modified')),
    ('siblings', 'suffix'): (('restatement', 'enable'),),
    ('lessons', 'page'): ('history',),
}


def orphaned_keys(cfg, turned_on):
    """[(names, section, key)] for each key the config sets that no check
    it turns on would read: `names` are the bundled plugins that would,
    any one of which the config could turn on. `turned_on` holds the
    bundled names the config lists or disables."""
    found = []
    for name, (section, keys) in OWN_KEYS.items():
        for key in keys:
            if name in turned_on or key not in cfg.section(section):
                continue
            readers = ALSO_READ_BY.get((section, key), ())
            if any(reader_on(cfg, turned_on, reader) for reader in readers):
                continue
            names = [name] + [reader for reader in readers
                              if isinstance(reader, str)]
            found.append((names, section, key))
    return found


def reader_on(cfg, turned_on, reader):
    """Is an ALSO_READ_BY reader on under this config?"""
    if isinstance(reader, str):
        return reader in turned_on
    check, setting = reader
    return bool(cfg.section(check).get(setting))
