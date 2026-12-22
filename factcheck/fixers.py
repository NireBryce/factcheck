"""Fixers: commands that rewrite files, as opposed to checks that report.

A fixer is not part of `check`'s aggregate and never gates a run: `check`
must not change the files it reports on. Findings that a fixer resolves
(`STALE CONTENTS`) name the fixer in their message instead. Fixers have
their own table, separate from the check registry, because the two kinds
share nothing but the CLI.
"""
FIXERS = {}
# Per-fixer usage line, for a fixer whose arguments aren't files.
USAGE = {}
# name -> {section: (key, ...)}, for the fixers that declare `reads`.
READS = {}


def fixer(name, usage=None, reads=None):
    """Registers `fn(root, cfg, args) -> int | None` as the `name`
    subcommand. `args` is the list of command-line arguments after the
    command name, never empty: with none, the CLI prints the usage line
    instead of calling `fn`. A returned int is the exit status (None
    means 0). `usage` replaces the default `<file.md> [file.md ...]`
    usage line and must end with a newline, because the CLI prints it as
    given. `reads` declares the config keys the fixer reads, in the form
    `registry.check` takes."""
    def register(fn):
        # As in registry.check: loading the same plugin module again (a
        # test suite does) replaces its fixer; a different function under
        # a taken name is a bug.
        old = FIXERS.get(name)
        if old is not None:
            assert (old.__module__, old.__qualname__) == (
                fn.__module__, fn.__qualname__), (
                f"fixer {name!r} registered twice")
        FIXERS[name] = fn
        if usage:
            USAGE[name] = usage
        if reads is not None:
            READS[name] = {section: tuple(keys)
                           for section, keys in reads.items()}
        return fn
    return register
