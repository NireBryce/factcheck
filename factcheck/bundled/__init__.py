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

# The config keys only a bundled plugin reads, by check name. A config
# that sets one while the plugin is off has most likely lost (or never
# gained) its `[plugins] bundled` line, and the run would silently stop
# checking what the config describes; `plugins.check_bundled` makes that
# an error. Keys a built-in also reads are left out (`[siblings]
# required-words`, which a `caps` limit can name) or listed in SHARED.
OWN_KEYS = {
    'contents': ('contents', ('exempt', 'min-headings')),
    'dates': ('dates', ('exempt', 'scopes')),
    'siblings': ('siblings', ('budget', 'fold-heading', 'exempt')),
    'lessons-index': ('lessons', ('dir', 'exempt', 'fields', 'marker',
                                  'shape', 'columns', 'rule-column',
                                  'home-column', 'min-overlap')),
    'history': ('history', ('enable',)),
    'no-faces': ('no-faces', ('exempt', 'glyphs', 'ascii-faces',
                              'allow-marker')),
}
# (check, section, key) -> the built-in that reads the key too; the key
# counts as the bundled plugin's own only while that built-in's
# `enable` is off.
SHARED = {
    ('dates', 'dates', 'line'): 'drift',
    ('siblings', 'siblings', 'suffix'): 'restatement',
}


def orphaned_keys(cfg, turned_on):
    """[(check, section, key)] for each key the config sets that only a
    bundled plugin outside `turned_on` would read."""
    found = []
    owned = [(name, section, key)
             for name, (section, keys) in OWN_KEYS.items() for key in keys]
    owned += [(name, section, key)
              for (name, section, key), builtin in SHARED.items()
              if not cfg.section(builtin).get('enable')]
    for name, section, key in owned:
        if name not in turned_on and key in cfg.section(section):
            found.append((name, section, key))
    return found
