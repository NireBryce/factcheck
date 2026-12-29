"""The names that text portals had before they were called that.

The `portals` check was `blocks`, its fixer `fix-portals` was `fix-blocks`,
and its settings were `[blocks]` and the `blocks` scope. Consumers' configs,
hooks and CI jobs have the old names, so factcheck still takes them, and
reads each one as the new name. Nothing prints the old names.

The command line (cli.py), the config (config.py) and the test helpers
(testing.py) translate names with this module. The `block` selector of a
pin is translated in pins.py. The keyword in a marker is `block:`, which is
no old name: the text portal specification defines it.
"""
# The names of a check, a fixer and a config section.
OLD = {'blocks': 'portals', 'fix-blocks': 'fix-portals'}
# The names in `[scopes]`.
SCOPES = {'blocks': 'portals', 'blocks-exclude': 'portals-exclude'}


def current(name, taken=()):
    """The name that `name` has now. A name in `taken`, such as that of a
    check that a plugin registered, is not an old one."""
    return name if name in taken else OLD.get(name, name)


def renamed(table, names):
    """(`table` with the old keys of `names` replaced, in the same order;
    the (old, new) pairs of which the table has both)."""
    both = [(old, new) for old, new in names.items()
            if old in table and new in table]
    return {names.get(key, key): value for key, value in table.items()}, both
