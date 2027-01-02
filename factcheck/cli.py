"""Argument handling and dispatch.

The subcommands come from the check registry: `factcheck <check-name>` runs
one check, `factcheck check` runs them all in registered order, and
`factcheck checks` lists what is registered (built-ins and plugins). A
`--skip=name` that names no check is an error. Every `--skip` and every
capability skip is printed; a check in `[checks] disabled` is left out of
`check` without a line, because the config already records that decision. A
bundled plugin (`factcheck.bundled`) is registered but runs only where
`[plugins] bundled` lists it; naming it as the command while it is off
exits 2, because "no findings" would suggest that it ran.

Exit codes: 0 = no findings or only REVIEW findings (the output says
which), 1 = at least one hard finding (also REVIEW findings, with
--fail-on-review), 2 = the run could not do its job: a usage error, a
config or plugin error, or a check that could not run (no git checkout,
a file that is not UTF-8, a check that returned something other than
Findings).
"""
import dataclasses
import os
import sys
from pathlib import Path

from . import (capabilities, checks, config, configtypes, fixers, gitfiles,
               oldnames, pintool, plugins, registry, report)
from .findings import Finding
from .textfile import NotText

# Commands that had another name in the nixos-configs script factcheck
# was extracted from. The CLI answers an old name with the new one instead
# of "unknown command".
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
  fix-generated [dry-run] <f...>  rewrite generated regions from their sources
  fix-mirrors [dry-run] <id|all>  copy mirrors' source regions over targets
  fix-portals [dry-run] <f...>    rewrite text portals from the library
  pin-gen <file> ...   print (or --write: append) a pin's TOML, resolved
                       against today's file
  pin-show [ID]        where each configured pin resolves today
  <command> --help     that command's usage and what it does

global options:
  --root PATH          repository to check (default: cwd)
  --config PATH        config file to read. The default is the first of these
                       under the root: .agents/factcheck; .agents/.factcheck;
                       a file named factcheck or .factcheck in the directory
                       .agents/factcheck, .agents/.factcheck, factcheck or
                       .factcheck; the legacy factcheck.toml
  --skip=a,b           leave named checks out of `check`
  --fail-on-review     exit 1 when the run printed a REVIEW finding, which
                       by itself never fails a run
  --format NAME        `lines` prints one line per finding, `grouped` puts each
                       file's findings together, `json` prints one JSON
                       object per finding; `auto` (default) is grouped on a
                       terminal and lines everywhere else
"""

# Help for `check` and `checks`, the two commands that are neither a
# check, a fixer nor a pin tool; `_help` prints each instead of the
# general USAGE, which a bare `factcheck --help` still prints.
COMMAND_HELP = {
    'check': (
        "usage: factcheck [global options] check [repo-root]\n"
        "check: run every check the config turns on, in registered "
        "order, over the repository at the optional repo-root argument "
        "or --root (default: the current directory); a bare `factcheck` "
        "runs it. A fixer is never part of the run, and --skip and "
        "[checks] disabled leave named checks out. Exit 0 with no "
        "findings or only REVIEW findings, 1 on a hard finding (also "
        "with --fail-on-review), 2 when a check could not run or the "
        "config is bad. To run one check, name it: `factcheck "
        "<check-name>` (`factcheck checks` lists them).\n"),
    'checks': (
        "usage: factcheck [global options] checks\n"
        "checks: list every registered check, built-in and plugin, one "
        "per line, each with the capabilities it needs and, for a "
        "bundled one, whether the config turns it on; then one line "
        "naming the fixers. The config is the one at --root (default: "
        "the current directory), or the --config file.\n"),
}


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
    back None. The error raised here names the check and its function."""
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
    for item in items:
        if not (isinstance(item.path, (str, os.PathLike))
                and isinstance(item.message, str)):
            raise _BadCheckResult(
                f"{where} returned a Finding with path {item.path!r} and "
                f"message {item.message!r}; both must be text")
    return items


def _not_text_line(name, error, root):
    """The line printed when `name`, a check or command, could not run
    because of a file that is not UTF-8. The file is written relative to
    `root` when it is under it."""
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


def _current(names):
    """`names` of checks, with each old name replaced by the new one."""
    return {oldnames.current(name, registry.CHECKS) for name in names}


def _refusal(cmd, cfg, skip):
    """The line saying why `cmd` will not run with this config and these
    `--skip` names, or None when it will."""
    names = set(registry.names())
    if unknown := skip - names:
        return f"unknown check(s) in --skip: {sorted(unknown)}"
    if cmd != 'check' and cmd not in names:
        return f"unknown command {cmd!r} -- try `factcheck checks`"

    # A name in `disabled` that is no check is an error, as in --skip,
    # because the check it named was likely renamed or removed. cli.main
    # has already loaded the plugins, so the names of their checks are
    # valid here.
    disabled = _current(cfg.disabled())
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


def _report(cmd, findings, no_git, layout, out, fail_on_review=False):
    """Prints a run's findings and status line; returns the exit code.
    `no_git` names the checks that could not run without a git checkout,
    `layout` is 'lines', 'grouped' or 'json', and `fail_on_review` makes a
    printed REVIEW finding exit 1. In the `json` layout the findings go to
    `out` as one JSON object per line, and every status line goes to
    stderr, so a program can read stdout as JSON Lines."""
    status = sys.stderr if layout == 'json' else out
    if layout == 'json':
        printed = report.json_lines(findings)
    else:
        is_grouped = layout == 'grouped' and bool(findings)
        printed = (report.grouped(findings, report.terminal_width(),
                                  report.use_color(out), finished=not no_git,
                                  fail_review=fail_on_review)
                   if is_grouped else report.lines(findings))
    for line in printed:
        out.write(line + '\n')
    hard = [finding for finding in findings if not finding.review]
    if no_git:
        # A check that couldn't run has not passed, so the run exits 2.
        status.write(f"{cmd}: {len(no_git)} check(s) could not run without "
                     f"a git checkout -- pass the repository with --root\n")
        return 2
    if hard:
        return 1
    if fail_on_review and findings:
        status.write(f"{cmd}: REVIEW findings fail this run "
                     f"(--fail-on-review)\n")
        return 1
    if not findings:
        status.write(f"{cmd}: no findings\n")
    elif not hard and layout != 'grouped':
        # `grouped` leaves this out: its count line already says the run
        # passed with findings to review.
        status.write(f"{cmd}: only REVIEW findings (heuristic, needs a "
                     f"human look) -- not failing on those alone\n")
    return 0


def _run_checks(cmd, root, cfg, skip, out, layout='lines',
                fail_on_review=False):
    # In the json layout the findings go to `out` and every other line the
    # run prints goes to stderr, so stdout stays one JSON object per line.
    status = sys.stderr if layout == 'json' else out
    skip = _current(skip)
    if cmd == 'checks':
        return _list_checks(cfg, out)

    cap_skip = _capability_skips()
    if refusal := _refusal(cmd, cfg, skip):
        status.write(refusal + '\n')
        return 2

    disabled = _current(cfg.disabled())
    all_findings = []
    no_git = []
    for name, entry in registry.active(cfg):
        if cmd not in (name, 'check') or name in skip or name in disabled:
            continue
        if name in cap_skip:
            status.write(f"{name}: skipped (needs {cap_skip[name]}, "
                         f"unavailable here)\n")
            continue
        try:
            all_findings += [
                _repo_relative(finding, root) for finding
                in _findings_of(name, entry, entry.fn(root, cfg))]
        except gitfiles.NotAGitCheckout as error:
            status.write(f"{name}: skipped -- {error}; it reads git-tracked "
                         f"files\n")
            no_git.append(name)
        except _BadCheckResult as error:
            status.write(f"{error}\n")
            return 2
        except NotText as error:
            status.write(_not_text_line(name, error, root))
            return 2
        except UnicodeDecodeError as error:
            # A plugin that reads with Path.read_text(): its error does not
            # name the file, so the message says how to get the name.
            status.write(f"{name}: could not run -- a file it read is not "
                         f"UTF-8 text ({error.reason} at byte {error.start}); "
                         f"read files with factcheck.textfile.read_text to "
                         f"have the file named\n")
            return 2

    if cmd == 'check' and skip:
        status.write(f"check: skipped {', '.join(sorted(skip))} (--skip)\n")
    return _report(cmd, all_findings, no_git, layout, out, fail_on_review)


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
    cmd = _command(cmd)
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
    if cmd in COMMAND_HELP:
        out.write(COMMAND_HELP[cmd])
        return 0
    out.write(f"unknown command {cmd!r} -- try `factcheck checks`\n")
    return 2


def _command(name):
    """The command that `name` is now. A plugin can register a command
    under a name that was once a built-in one."""
    return oldnames.current(name, {**registry.CHECKS, **fixers.FIXERS})


def _load_config(root, path):
    """The config of `root`, after checking the kind of each value that a
    built-in check reads (configtypes.py). Raises ConfigError."""
    cfg = config.load(root, path)
    if found := configtypes.problems(cfg.data):
        raise config.ConfigError('\n'.join(f"{cfg.source}: {problem}"
                                           for problem in found))
    return cfg


def _takes_files(cmd):
    """True for a fixer or a pin tool. Its arguments are files, and no
    argument is the repository root."""
    return cmd in fixers.FIXERS or cmd in pintool.COMMANDS


def _is_known(cmd):
    """True when `cmd` is a command now. A command that a plugin adds is
    known only after the plugins load."""
    return (cmd in ('check', 'checks') or _command(cmd) in registry.CHECKS
            or _takes_files(_command(cmd)))


def _help_after_plugins(positional, root_override, config_override, out):
    """`--help` for any command, including a check a plugin registers.
    A built-in command, fixer or pin tool is answered at once, so its
    help works outside a repository. Any other name may be a plugin's
    check, which is registered only once the config's plugins load, so
    the config is read and its plugins loaded first; without that, a
    registered plugin check would get "unknown command"."""
    cmd = positional[0] if positional else None
    if not (cmd is None or cmd in RENAMED or _is_known(cmd)):
        root_arg = positional[1] if len(positional) > 1 else None
        root = Path(root_override or root_arg or Path.cwd()).resolve()
        if root.is_dir():
            try:
                plugins.load(_load_config(root, config_override))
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
    fail_on_review: bool = False
    format: str = 'auto'
    help: bool = False


class _UsageError(Exception):
    """The command line can't be parsed; the message says why."""


def _parse_args(argv):
    args = _Args()
    words = iter(argv)
    for word in words:
        option, equals, value = word.partition('=')
        if option in ('--root', '--config', '--format'):
            if not equals:
                value = next(words, None)
                if value is None:
                    raise _UsageError(f"{word} needs a value")
            setattr(args, option[2:], value)
            if args.format not in report.FORMATS:
                raise _UsageError(f"--format is auto, lines, grouped or "
                                  f"json, not {args.format!r}")
        elif word == '--fail-on-review':
            args.fail_on_review = True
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


def _asks_for_json(argv):
    """True when `argv` asks for `--format json`, for an error raised before
    the arguments are parsed."""
    return '--format=json' in argv or ('--format', 'json') in zip(argv, argv[1:])


class _CannotRun(Exception):
    """The command can't run with these arguments; the message says why."""


def _find_root(cmd, args):
    """The repository root to use: `--root`, else the argument after a
    check, else the current directory. Raises _CannotRun when that is not a
    directory or the command takes no argument."""
    # A check command takes an optional positional repo-root --
    # `factcheck siblings /path/to/repo`, which is how hooks and scripts
    # call it. Ignoring that argument would run the check on the current
    # directory instead, and it could exit 0 without reading the right
    # repository. A fixer's or pin tool's arguments are its files, never
    # the root: taking the first one as the root would load config from
    # `<page>/.agents/factcheck`.
    argument = args.positional[1] if len(args.positional) > 1 else None
    root_arg = None if _takes_files(_command(cmd)) else argument
    root = Path(args.root or root_arg or Path.cwd()).resolve()
    if not root.is_dir():
        raise _CannotRun(
            f"not a directory: {args.root or root_arg} -- `{cmd}` takes an "
            f"optional repository root (or --root); to run one check, name "
            f"it (`factcheck checks` lists them)")
    if argument is not None and (cmd == 'checks' or not _is_known(cmd)):
        raise _CannotRun(f"unexpected argument {argument!r} for {cmd!r}")
    return root


def _load_for_unknown(cmd, args):
    """Loads the plugins when `cmd` is not known yet and one of them may
    register it. Returns the root they were loaded from, or None when it
    loaded none.

    The argument after such a command is the root if the command is a check
    and a file if it is a fixer, and only the plugins say which. So the
    root here is `--root`, else the argument when it is a directory, else
    the current directory."""
    if _is_known(cmd):
        return None
    argument = args.positional[1] if len(args.positional) > 1 else None
    if argument is not None and not Path(argument).is_dir():
        argument = None
    root = Path(args.root or argument or Path.cwd()).resolve()
    if not root.is_dir():
        return None
    plugins.load(_load_config(root, args.config))
    return root


def _prepare(cmd, args):
    """(root, config) for `cmd`, with the plugins loaded unless it is a
    built-in fixer or pin tool, which needs none. Raises _CannotRun,
    ConfigError or PluginConfigError."""
    loaded_from = _load_for_unknown(cmd, args)
    root = _find_root(cmd, args)
    if loaded_from not in (None, root):
        # The argument was a directory, and the plugins there register
        # `cmd` as a fixer. A fixer's root is never its argument, so its
        # own root may not register that fixer at all.
        raise _CannotRun(
            f"unexpected argument {args.positional[1]!r} for {cmd!r}")
    cfg = _load_config(root, args.config)
    if loaded_from is None and not _takes_files(_command(cmd)):
        plugins.load(cfg)
    return root, cfg


def _run_on_files(cmd, root, cfg, files, out):
    """Runs a fixer or a pin tool. Fixers rewrite files, so they take
    explicit paths and are never part of `check`."""
    if cmd in fixers.FIXERS and not files:
        out.write(fixers.USAGE.get(
            cmd, f"usage: factcheck {cmd} <file.md> [file.md ...]\n"))
        return 2
    try:
        if cmd in fixers.FIXERS:
            return fixers.FIXERS[cmd](root, cfg, files) or 0
        return pintool.run(cmd, root, cfg, files, out)
    except NotText as error:
        out.write(_not_text_line(cmd, error, root))
        return 2
    except OSError as error:
        reason = error.strerror or error
        named = f"{error.filename}: " if error.filename else ''
        out.write(f"{cmd}: could not run -- {named}{reason}\n")
        return 2


def main(argv=None, out=None):
    out = out or sys.stdout
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        args = _parse_args(argv)
    except _UsageError as error:
        errors = sys.stderr if _asks_for_json(argv) else out
        errors.write(f"{error}\n" + USAGE)
        return 2
    if args.help:
        return _help_after_plugins(args.positional, args.root, args.config,
                                   out)
    cmd = args.positional[0] if args.positional else 'check'
    if cmd in RENAMED:
        out.write(RENAMED[cmd] + '\n')
        return 2
    try:
        root, cfg = _prepare(cmd, args)
    except (_CannotRun, config.ConfigError,
            plugins.PluginConfigError) as error:
        errors = sys.stderr if args.format == 'json' else out
        errors.write(f"{error}\n")
        return 2
    cmd = _command(cmd)
    if _takes_files(cmd):
        return _run_on_files(cmd, root, cfg, args.positional[1:], out)
    return _run_checks(cmd, root, cfg, args.skip, out,
                       report.choose(args.format, out), args.fail_on_review)
