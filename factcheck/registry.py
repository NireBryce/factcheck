"""The check registry.

`@check("name")` on `fn(root, cfg) -> [Finding]` makes `fn` the subcommand
`name` and, unless it is a bundled plugin (below), part of `check`'s
aggregate run. There is no second list of names to keep in step: a check
that isn't registered isn't a subcommand.

`order` fixes where a check's findings print in `check`'s combined output;
a check without one runs after all ordered checks, in registration order.

`needs` names capabilities the check requires (e.g. `needs=("nix",)` --
see `capabilities`). A check whose capability is unavailable is skipped,
with a line saying so; it is never silently absent.

`reads` declares the config keys the check reads, as
`{section: (key, ...)}`, so the `config-keys` check can report a key in
the config that nothing reads, such as a misspelled or renamed one. A key
may be an `fnmatch` pattern: `'*-counter'`, or `'*'` for a section whose
keys are names the user picks. A check that leaves `reads` out declares
nothing, and `config-keys` then accepts any key in the section named after
the check.

A check registered from a module under `factcheck.bundled` is a bundled
plugin (`Check.bundled`): registered like any other, so its name is a
valid `--skip` or `[checks] disabled` entry and it has `--help`, but run
only where the config's `[plugins] bundled` lists it. Deciding this from
the module rather than a decorator argument keeps the opt-in in one
place: a module in that package cannot register an always-on check.

Re-registration rules, kept from the nixos-configs script factcheck was
extracted from: a plugin module may be exec'd afresh (a new function
object each time), so the same module+qualname *replaces* its entry and
keeps the original registration sequence; a *different* function under
a taken name is a bug and asserts.
"""
CHECKS = {}
_UNORDERED = 10_000
BUNDLED_PACKAGE = 'factcheck.bundled'


class Check:
    """A registered check: its name, print order, registration sequence,
    function, required capabilities, the config keys it reads (None when
    it does not declare them), and whether it is a bundled plugin (off
    unless `[plugins] bundled` lists it)."""

    def __init__(self, name, order, seq, fn, needs, reads=None):
        self.name = name
        self.order = order
        self.seq = seq
        self.fn = fn
        self.needs = tuple(needs)
        self.reads = None if reads is None else {
            section: tuple(keys) for section, keys in reads.items()}
        self.bundled = fn.__module__.startswith(BUNDLED_PACKAGE + '.')


def check(name, order=None, needs=(), reads=None):
    """Registers `fn(root, cfg) -> [Finding]` as the subcommand `name` and
    returns `fn` unchanged. `order` is a number: checks with a lower one
    print first, and a check without one prints after every ordered check,
    in registration order. `needs` is a tuple of capability names
    (`capabilities`); where one is missing, the check is skipped with a
    line saying so. `reads` declares the config keys the check reads
    (see the module docstring). Registering a different function under a
    taken name raises AssertionError; loading the same module again
    replaces its entry."""
    def register(fn):
        old = CHECKS.get(name)
        if old is not None:
            same = (old.fn.__module__, old.fn.__qualname__) == (
                fn.__module__, fn.__qualname__)
            assert same, f"check {name!r} registered twice"
        CHECKS[name] = Check(
            name,
            _UNORDERED if order is None else order,
            old.seq if old else len(CHECKS),
            fn,
            needs,
            reads)
        return fn
    return register


def registered():
    """[(name, Check)] in run order."""
    in_order = sorted(CHECKS.values(),
                      key=lambda entry: (entry.order, entry.seq))
    return [(entry.name, entry) for entry in in_order]


def names():
    """Registered check names, in run order."""
    return [name for name, _ in registered()]


def bundled_names():
    """Names of the registered bundled-plugin checks, in run order."""
    return [name for name, entry in registered() if entry.bundled]


def active(cfg):
    """[(name, Check)] in run order that a run with `cfg` executes before
    `--skip` and `[checks] disabled` apply: every check except a bundled
    one the config's `[plugins] bundled` doesn't list."""
    turned_on = set(cfg.section('plugins').get('bundled', []))
    return [(name, entry) for name, entry in registered()
            if not entry.bundled or name in turned_on]
