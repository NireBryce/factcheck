"""The `pin-gen` and `pin-show` commands.

They are neither checks nor fixers: they read the config and the pinned
files, and the only thing they write is a pin's TOML. `cli.main` calls
`run`, and `factcheck.pins` resolves the pins.
"""
import json
from pathlib import Path

from . import config, pins
from .textfile import read_text, split_lines

COMMANDS = ('pin-gen', 'pin-show')

HELP = {
    'pin-gen': (
        "usage: factcheck pin-gen <file> --id NAME "
        "(--line N | --start S [--end E] | --heading NAME [--level N] | "
        "--portal NAME) [--contains TEXT] [--write]\n"
        "pin-gen: resolve a selector against the file as it stands today "
        "and print the pin's TOML (--write appends it to the config "
        "file). contains is filled with the region's first non-blank "
        "line unless given, so every generated pin is a drift tripwire. "
        "--block NAME is the old spelling of --portal NAME."),
    'pin-show': (
        "usage: factcheck pin-show [ID]\n"
        "pin-show: print where every configured pin resolves today, as "
        "`id file:lo-hi` plus a preview; exit 1 when any pin does not "
        "resolve, so external tooling can treat that as drift."),
}

# The keys of a `[[pins]]` table that pin-gen writes after `id` and `file`,
# in the order it writes them.
_SELECTOR_ORDER = ('line', 'start', 'end', 'heading', 'level', 'portal',
                   'contains')
_GEN_FLAGS = {'id', 'write', 'block', *_SELECTOR_ORDER}


class _UsageError(Exception):
    """The pin-gen arguments can't be used; the message is what to print."""


def run(cmd, root, cfg, args, out):
    """Runs pin command `cmd` with its arguments `args`; returns the exit
    code."""
    command = _show if cmd == 'pin-show' else _generate
    return command(root, cfg, args, out)


def _usage_error(problem=''):
    return _UsageError(problem + HELP['pin-gen'])


def _split_args(args):
    """({flag: value}, [positional]) from pin-gen's arguments."""
    flags, positional = {}, []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == '--write':
            flags['write'] = 'yes'
            index += 1
        elif arg.startswith('--') and '=' in arg:
            name, value = arg[2:].split('=', 1)
            flags.setdefault(name, value)
            index += 1
        elif arg.startswith('--'):
            if index + 1 >= len(args):
                raise _usage_error(f"{arg} needs a value\n")
            flags[arg[2:]] = args[index + 1]
            index += 2
        else:
            positional.append(arg)
            index += 1
    return flags, positional


def _requested_pin(args):
    """(pin, write) for pin-gen's arguments: the `[[pins]]` table they
    describe, and whether `--write` was given."""
    flags, positional = _split_args(args)
    if unknown := sorted(set(flags) - _GEN_FLAGS):
        raise _usage_error(f"unknown flag(s): {', '.join(unknown)}\n")
    if len(positional) != 1 or not positional[0]:
        raise _usage_error()
    if not flags.get('id'):
        raise _usage_error("pin-gen needs --id NAME\n")
    file_arg = positional[0]
    if Path(file_arg).is_absolute():
        raise _UsageError(f"pin files are repo-relative: {file_arg}\n")
    pin = {'id': flags['id'], 'file': file_arg}
    for key in ('line', 'level'):
        if key in flags:
            try:
                pin[key] = int(flags[key])
            except ValueError:
                raise _UsageError(f"--{key} must be an integer: "
                                  f"{flags[key]!r}\n") from None
    for key in ('start', 'end', 'heading', 'contains', 'portal'):
        if key in flags:
            pin[key] = flags[key]
    if 'block' in flags:
        # The old name of the `portal` selector; the generated TOML uses
        # the current one.
        if 'portal' in pin:
            raise _UsageError("--block is the old name of --portal; pass "
                              "one of them\n")
        pin['portal'] = flags['block']
    return pin, bool(flags.get('write'))


def _first_line(lines):
    """The first non-blank line of `lines`, stripped, or ''."""
    return next((line.strip() for line in lines if line.strip()), '')


def _toml_string(value):
    """`value` as an ASCII TOML basic string, so that any terminal can print
    it. JSON's escapes are TOML's, except that JSON writes a character above
    U+FFFF as a surrogate pair and leaves DEL as it is, and TOML refuses
    both, so those two are escaped here."""
    escaped = ''.join(
        f'\\U{ord(char):08x}' if ord(char) > 0xFFFF
        else '\\u007f' if char == '\x7f'
        else json.dumps(char)[1:-1]
        for char in value)
    return f'"{escaped}"'


def _toml_block(pin):
    lines = ['[[pins]]']
    for key in ('id', 'file', *_SELECTOR_ORDER):
        if key in pin:
            value = pin[key]
            shown = value if isinstance(value, int) else _toml_string(value)
            lines.append(f"{key} = {shown}")
    return '\n'.join(lines) + '\n'


def _append(cfg, root, text):
    """Appends `text` to the config file, creating it if there is none;
    returns the file's path."""
    target = (cfg.source if cfg.source and cfg.source.is_file()
              else config.new_file(root))
    target.parent.mkdir(parents=True, exist_ok=True)
    separator = '' if not target.exists() or \
        read_text(target).endswith('\n') else '\n'
    with open(target, 'a', encoding='utf-8') as handle:
        handle.write(separator + text)
    return target


def _generate(root, cfg, args, out):
    try:
        pin, write = _requested_pin(args)
    except _UsageError as error:
        out.write(str(error))
        return 2
    try:
        pins.parse_pin(pin, f"pin {pin['id']!r}")
        first, last, lines = pins.resolve(root, pin)
    except pins.PinError as error:
        out.write(f"will not generate an unresolvable pin: {error}\n")
        return 2
    if 'contains' not in pin:
        span = split_lines(pins.span_text(lines, first, last))
        if 'heading' in pin:
            # The selector already matches the heading line, so take
            # `contains` from the first line of the section's body.
            span = span[1:]
        if contains := _first_line(span):
            pin['contains'] = contains

    text = _toml_block(pin)
    if write:
        target = _append(cfg, root, text)
        out.write(f"wrote {target}:\n{text}")
    else:
        out.write(text)
        out.write(f"-- append to {cfg.source or config.new_file(root)} "
                  f"or rerun with --write\n")
    return 0


def _show(root, cfg, args, out):
    try:
        all_pins = pins.parse(cfg.section('pins'))
    except pins.PinError as error:
        out.write(f"{error}\n")
        return 2
    if args:
        wanted = set(args)
        all_pins = [pin for pin in all_pins if pin['id'] in wanted]
        missing = wanted - {pin['id'] for pin in all_pins}
        if missing:
            out.write(f"no such pin(s): {', '.join(sorted(missing))}\n")
            return 2
    if not all_pins:
        out.write("no pins configured\n")
        return 0
    failures = 0
    for pin in all_pins:
        try:
            first, last, lines = pins.resolve(root, pin)
        except pins.PinError as error:
            out.write(f"{pin['id']} {pin['file']}: {error}\n")
            failures += 1
            continue
        preview = _first_line(
            split_lines(pins.span_text(lines, first, last)))
        if len(preview) > 72:
            preview = preview[:69] + '...'
        out.write(f"{pin['id']} {pin['file']}:{first}-{last}  {preview}\n")
    return 1 if failures else 0
