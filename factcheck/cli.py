"""Argument handling and dispatch.

The subcommand table IS the check registry: `factcheck <check-name>` runs
one check, `factcheck check` runs them all in registered order, and
`factcheck checks` lists what is registered (built-ins and plugins). A
`--skip=name` that names no check is an error. Every `--skip` and every
capability skip is printed; a check in `[checks] disabled` is left out of
`check` without a line, because the config already records that
decision. A bundled plugin (`factcheck.bundled`) is registered but runs
only where `[plugins] bundled` lists it; run by name while off, it refuses rather
than report a findings-less pass.

Exit codes: 0 = no findings or only REVIEW findings (the output says
which), 1 = at least one hard finding, 2 = the run could not do its job:
a usage error, a config or plugin error, or a check that could not run
(no git checkout, a file that is not UTF-8, a check that returned
something other than Findings).
"""
import dataclasses
import sys
from pathlib import Path

from . import (capabilities, checks, config, fixers, gitfiles, pintool,
               plugins, registry)
from .findings import Finding, see_lines
from .textfile import NotText

# Commands that had another name in the nixos-configs script factcheck
# was extracted from. A user (or a doc) reaching for the old name gets
# the new one, not "unknown command".
RENAMED = {
    'gen-contents': (
        "`gen-contents` is now `factcheck fix-contents <page.md...>`: it "
        "takes the pages to rewrite. There is no whole-tree form, because "
        "it would add Contents blocks to pages exempt from them."),
}

USAGE = """\
usage: factcheck [global options] [command]

commands:
  check                run every check the config turns on (default)
  <check-name>         run one check (`factcheck checks` lists them)
  checks               list registered checks and fixers
  fix-contents <f...>  rewrite pages' Contents blocks (a fixer, not a check)
  fix-refs apply|dry-run [OLD=NEW...]
                       rewrite references to paths moved with `git mv`
  fix-generated <f...> rewrite generated regions from their sources
  fix-mirrors <id|all> copy mirrors' source regions over their targets
  fix-blocks <f...>    rewrite files' library blocks from the block library
  pin-gen <file> ...   print (or --write: append) a pin's TOML, resolved
                       against today's file
  pin-show [ID]        where each configured pin resolves today
  <command> --help     that command's usage and what it does

global options:
  --root PATH          repository to check (default: cwd)
  --config PATH        config file location (default: <root>/.agents/factcheck;
                       legacy <root>/factcheck.toml still read)
  --skip=a,b           leave named checks out of `check`
"""

def _capability_skips():
    """{name: capability} for checks whose capability isn't available."""
    skips = {}
    for name, entry in registry.registered():
        missing = [need for need in entry.needs
                   if not capabilities.available(need)]
        if missing:
            skips[name] = missing[0]
    return skips


class _BadCheckResult(Exception):
    """A check returned something other than an iterable of Findings."""


def _findings_of(name, entry, result):
    """`result` as a list of Findings, or _BadCheckResult naming the check.

    A plugin that cannot import factcheck (a stdlib-only hook module) can
    hand back plain strings, and a check with no `return` statement hands
    back None. Without this, the run died later in `see_lines` with an
    AttributeError that named neither the check nor its plugin."""
    where = f"check {name!r} ({entry.fn.__module__}.{entry.fn.__qualname__})"
    want = "; a check must return a list of factcheck.findings.Finding"
    if (result is None or isinstance(result, (str, bytes))
            or not hasattr(result, '__iter__')):
        raise _BadCheckResult(
            f"{where} returned {type(result).__name__}{want}")
    items = list(result)
    bad = sorted({type(item).__name__ for item in items
                  if not isinstance(item, Finding)})
    if bad:
        raise _BadCheckResult(
            f"{where} returned a list containing {', '.join(bad)}{want}")
    return items


def _not_text_line(name, error, root):
    """The could-not-run line for a NotText: the check or command, then
    the file relative to `root` when it is under it."""
    try:
        shown = error.path.relative_to(root).as_posix()
    except ValueError:
        shown = error.path
    return f"{name}: could not run -- {error.describe(shown)}\n"


def _repo_relative(finding, root):
    """`finding` with the files it names written relative to `root`, so a
    finding's line is the same in every checkout (issue 106). Checks build
    paths either way, and some put a resolved path in the message as well
    as in the path field. A path field that is absolute and inside the
    root becomes relative, and `<root>/` is dropped wherever it appears in
    the message. A path outside the root, such as a --config file kept
    elsewhere, is left as given. Only the printed copy changes: a check's
    own Finding objects, which plugin tests compare, keep what the check
    gave."""
    path, message = finding.path, finding.message
    if Path(path).is_absolute() and Path(path).is_relative_to(root):
        path = Path(path).relative_to(root).as_posix()
    message = message.replace(f"{root.as_posix()}/", '')
    if (path, message) == (finding.path, finding.message):
        return finding
    return dataclasses.replace(finding, path=path, message=message)


def _bundled_hint(name):
    return (f"`{name}` is a bundled plugin, off unless the config turns it "
            f"on: [plugins] bundled = [\"{name}\"]")


def _list_checks(cfg, out):
    """`factcheck checks`: every registered check, then the fixers."""
    active = dict(registry.active(cfg))
    for name, entry in registry.registered():
        notes = [f"needs {', '.join(entry.needs)}"] if entry.needs else []
        if entry.bundled:
            notes.append('bundled, ' + ('on' if name in active else 'off'))
        note = f"  ({'; '.join(notes)})" if notes else ''
        out.write(f"{name}{note}\n")
    if fixers.FIXERS:
        out.write('fixers: ' + ', '.join(sorted(fixers.FIXERS)) + '\n')
    return 0


def _refusal(cmd, cfg, skip):
    """The line saying why `cmd` will not run with this config and these
    `--skip` names, or None when it will."""
    names = set(registry.names())
    if unknown := skip - names:
        return f"unknown check(s) in --skip: {sorted(unknown)}"
    if cmd != 'check' and cmd not in names:
        return f"unknown command {cmd!r} -- try `factcheck checks`"

    # `disabled` is validated strictly too, like --skip: the config
    # records decisions, and a name nothing answers to is a stale
    # decision the run should surface, not silently drop. It sits after
    # plugins.load (cli.main), so plugin-registered names are legal here.
    disabled = cfg.disabled()
    if unknown := disabled - names:
        return f"unknown check(s) in [checks] disabled: {sorted(unknown)}"
    if cmd == 'check':
        return None
    # A check named as the command while switched off would run nothing
    # and print as "no findings". `check` leaves it out without a line
    # (the config records it); a run of that check by name is refused
    # with exit 2, like a check that could not run.
    if cmd in disabled or cmd in skip:
        how = '[checks] disabled' if cmd in disabled else '--skip'
        return (f"{cmd}: switched off by {how} -- refusing to report a "
                f"findings-less pass; remove it there or run `check`")
    if cmd not in dict(registry.active(cfg)):
        return (f"{cmd}: refusing to report a findings-less pass -- "
                f"{_bundled_hint(cmd)}")
    return None


def _report(cmd, findings, no_git, out):
    """Prints a run's findings and status line; returns the exit code.
    `no_git` names the checks that could not run without a git checkout."""
    for finding in findings:
        out.write(str(finding) + '\n')
    for line in see_lines(findings):
        out.write(line + '\n')
    hard = [finding for finding in findings if not finding.review]
    if no_git:
        # A check that couldn't run is not a pass: say so in the status.
        out.write(f"{cmd}: {len(no_git)} check(s) could not run without "
                  f"a git checkout -- pass the repository with --root\n")
        return 2
    if not findings:
        out.write(f"{cmd}: no findings\n")
    elif not hard:
        out.write(f"{cmd}: only REVIEW findings (heuristic, needs a human "
                  f"look) -- not failing on those alone\n")
    return 1 if hard else 0


def _run_checks(cmd, root, cfg, skip, out):
    if cmd == 'checks':
        return _list_checks(cfg, out)

    # Probed before anything can refuse the run, so every run with a
    # command pays the same probes.
    cap_skip = _capability_skips()
    if refusal := _refusal(cmd, cfg, skip):
        out.write(refusal + '\n')
        return 2

    disabled = cfg.disabled()
    all_findings = []
    no_git = []
    for name, entry in registry.active(cfg):
        if cmd not in (name, 'check') or name in skip or name in disabled:
            continue
        if name in cap_skip:
            out.write(f"{name}: skipped (needs {cap_skip[name]}, "
                      f"unavailable here)\n")
            continue
        try:
            all_findings += [
                _repo_relative(finding, root) for finding
                in _findings_of(name, entry, entry.fn(root, cfg))]
        except gitfiles.NotAGitCheckout as error:
            out.write(f"{name}: skipped -- {error}; it reads git-tracked "
                      f"files\n")
            no_git.append(name)
        except _BadCheckResult as error:
            out.write(f"{error}\n")
            return 2
        except NotText as error:
            out.write(_not_text_line(name, error, root))
            return 2
        except UnicodeDecodeError as error:
            # A plugin that reads with Path.read_text(): the error does not
            # carry the file, so say how to get it named.
            out.write(f"{name}: could not run -- a file it read is not "
                      f"UTF-8 text ({error.reason} at byte {error.start}); "
                      f"read files with factcheck.textfile.read_text to "
                      f"have the file named\n")
            return 2

    if cmd == 'check' and skip:
        out.write(f"check: skipped {', '.join(sorted(skip))} (--skip)\n")
    return _report(cmd, all_findings, no_git, out)


def _summary(name, fn):
    """What a check or fixer is, on one line: its module docstring's first
    paragraph when that opens with `<name>:` (how the modules introduce
    themselves), else the function's own docstring's."""
    import inspect

    def first(doc):
        return ' '.join((doc or '').split('\n\n')[0].split())
    mod = first(inspect.getdoc(inspect.getmodule(fn)))
    return mod if mod.startswith(f'{name}:') else first(inspect.getdoc(fn))


def _help(cmd, out):
    """`factcheck <command> --help`: that command's usage and summary;
    with no command, the general usage."""
    if cmd is None:
        out.write(USAGE)
        return 0
    if cmd in RENAMED:
        out.write(RENAMED[cmd] + '\n')
        return 0
    if cmd in fixers.FIXERS:
        out.write(fixers.USAGE.get(
            cmd, f"usage: factcheck {cmd} <file.md> [file.md ...]\n"))
        out.write(_summary(cmd, fixers.FIXERS[cmd]) + '\n')
        return 0
    if cmd in pintool.COMMANDS:
        out.write(pintool.HELP[cmd] + '\n')
        return 0
    if cmd in registry.CHECKS:
        out.write(f"usage: factcheck [global options] {cmd} [repo-root]\n")
        out.write(_summary(cmd, registry.CHECKS[cmd].fn) + '\n')
        if registry.CHECKS[cmd].bundled:
            out.write(_bundled_hint(cmd) + '\n')
        return 0
    if cmd in ('check', 'checks'):
        out.write(USAGE)
        return 0
    out.write(f"unknown command {cmd!r} -- try `factcheck checks`\n")
    return 2


def _help_after_plugins(positional, root_override, config_override, out):
    """`--help` for any command, including a check a plugin registers.
    A built-in command, fixer or pin tool is answered at once, so its
    help works outside a repository. Any other name may be a plugin's
    check, which is registered only once the config's plugins load, so
    the config is read and its plugins loaded first; without that, a
    registered plugin check would get "unknown command"."""
    cmd = positional[0] if positional else None
    known = (cmd is None or cmd in RENAMED or cmd in fixers.FIXERS
             or cmd in pintool.COMMANDS or cmd in registry.CHECKS
             or cmd in ('check', 'checks'))
    if not known:
        root_arg = positional[1] if len(positional) > 1 else None
        root = Path(root_override or root_arg or Path.cwd()).resolve()
        if root.is_dir():
            try:
                plugins.load(config.load(root, config_override))
            except (config.ConfigError, plugins.PluginConfigError) as error:
                out.write(f"{error}\n")
                return 2
    return _help(cmd, out)


@dataclasses.dataclass
class _Args:
    """The command line: the global options, and the words that are not
    options (the command first, then its arguments)."""
    positional: list[str] = dataclasses.field(default_factory=list)
    root: str | None = None
    config: str | None = None
    skip: set[str] = dataclasses.field(default_factory=set)
    help: bool = False


class _UsageError(Exception):
    """The command line can't be parsed; the message says why."""


def _parse_args(argv):
    args = _Args()
    words = iter(argv)
    for word in words:
        option, equals, value = word.partition('=')
        if option in ('--root', '--config'):
            if not equals:
                value = next(words, None)
                if value is None:
                    raise _UsageError(f"{word} needs a value")
            setattr(args, option[2:], value)
        elif word in ('-h', '--help'):
            args.help = True
        elif option == '--skip' and equals:
            args.skip |= {name for name in value.split(',') if name}
        elif word.startswith('-'):
            # After a pin tool's command word, unknown --flags are the
            # tool's own (--id, --heading, ...), parsed there; anywhere
            # else an unknown flag is an error.
            if not (args.positional
                    and args.positional[0] in pintool.COMMANDS):
                raise _UsageError(f"unknown flag {word}")
            args.positional.append(word)
        else:
            args.positional.append(word)
    return args


def main(argv=None, out=None):
    out = out or sys.stdout
    try:
        args = _parse_args(sys.argv[1:] if argv is None else argv)
    except _UsageError as error:
        out.write(f"{error}\n" + USAGE)
        return 2
    positional, skip = args.positional, args.skip
    root_override, config_override = args.root, args.config

    if args.help:
        return _help_after_plugins(positional, root_override,
                                   config_override, out)
    cmd = positional[0] if positional else 'check'
    if cmd in RENAMED:
        out.write(RENAMED[cmd] + '\n')
        return 2
    # A fixer a plugin registers is known only once the plugins load, and
    # its arguments are files, not the root. So for a name that is not a
    # built-in check, fixer or pin tool, and whose first argument is not a
    # directory (the root a plugin check may take), load the plugins from
    # the root a fixer uses first.
    plugins_loaded = False
    if (cmd not in ('check', 'checks') and cmd not in registry.CHECKS
            and cmd not in fixers.FIXERS and cmd not in pintool.COMMANDS
            and not (len(positional) > 1 and Path(positional[1]).is_dir())):
        probe_root = Path(root_override or Path.cwd()).resolve()
        if probe_root.is_dir():
            try:
                plugins.load(config.load(probe_root, config_override))
            except (config.ConfigError, plugins.PluginConfigError) as error:
                out.write(f"{error}\n")
                return 2
            plugins_loaded = True
    # A check command takes an optional positional repo-root --
    # `factcheck siblings /path/to/repo`, the shape hooks and scripts
    # call with. It must never be silently dropped: a root that stays
    # cwd makes the check scan the wrong repository and exit 0.
    # A fixer's or pin tool's arguments are its files, never the root:
    # taking the first one as the root would load config from
    # `<page>/.agents/factcheck`.
    root_arg = (positional[1] if len(positional) > 1
                and cmd not in fixers.FIXERS and cmd not in pintool.COMMANDS
                else None)
    root = Path(root_override or root_arg or Path.cwd()).resolve()
    if not root.is_dir():
        given = root_override or root_arg
        out.write(f"not a directory: {given} -- `{cmd}` takes an optional "
                  f"repository root (or --root); to run one check, name it "
                  f"(`factcheck checks` lists them)\n")
        return 2
    if len(positional) > 1 and cmd not in ('check', *registry.names(),
                                           *fixers.FIXERS, *pintool.COMMANDS):
        out.write(f"unexpected argument {positional[1]!r} for {cmd!r}\n")
        return 2
    try:
        cfg = config.load(root, config_override)
    except config.ConfigError as error:
        out.write(f"{error}\n")
        return 2

    # Fixers rewrite files, so they take explicit paths and never join
    # `check`'s aggregate; a fixer name never collides with a check name.
    if cmd in fixers.FIXERS:
        if len(positional) < 2:
            out.write(fixers.USAGE.get(
                cmd, f"usage: factcheck {cmd} <file.md> [file.md ...]\n"))
            return 2
        try:
            return fixers.FIXERS[cmd](root, cfg, positional[1:]) or 0
        except NotText as error:
            out.write(_not_text_line(cmd, error, root))
            return 2

    # The pin tools read config and prose and print; they need no plugin
    # registrations, so they dispatch before plugins load.
    if cmd in pintool.COMMANDS:
        try:
            return pintool.run(cmd, root, cfg, positional[1:], out)
        except NotText as error:
            out.write(_not_text_line(cmd, error, root))
            return 2

    if not plugins_loaded:
        try:
            plugins.load(cfg)
        except plugins.PluginConfigError as error:
            out.write(f"{error}\n")
            return 2
    return _run_checks(cmd, root, cfg, skip, out)
