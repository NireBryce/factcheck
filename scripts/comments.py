#!/usr/bin/env python3
"""Print the comments and docstrings of code files, one line each.

    scripts/comments.py [--grep REGEX] [PATH ...]

Each output line is `path:line: text`, the form editors and grep use, so
the prose in code can be read or searched without the code around it.
Skill `plain-prose` uses this to lint comments for mannered wording.

With no PATH, it reads every git-tracked file that is Python (a `.py`
name or a python shebang) or shell (a `.sh` or `.bash` name, or another
shebang). A PATH that is a directory means its tracked files of those
kinds. `--grep REGEX` prints only the lines the regex matches,
ignoring case. A bad regex, a PATH that does not exist, or a directory
outside a git checkout exits 2 with a message.

In Python, a comment is a `#` token and a docstring is the first string
statement of a module, class or function; other strings are code. In
shell, a comment is a line whose first non-blank character is `#`, not
counting the shebang; a `#` after code on the same line is left out,
because telling it apart from a `#` inside quotes needs a shell parser.

Fixture test: tests/test_comments_script.py.
"""
import ast
import io
import re
import subprocess
import sys
import tokenize
import warnings
from pathlib import Path

USAGE = "usage: scripts/comments.py [--grep REGEX] [PATH ...]"


def kind_of(path):
    """'python', 'shell' or None, from the file's name or its shebang."""
    if path.suffix == '.py':
        return 'python'
    if path.suffix in ('.sh', '.bash'):
        return 'shell'
    if path.suffix:
        return None
    try:
        with path.open(encoding='utf-8') as handle:
            first = handle.readline()
    except (OSError, UnicodeDecodeError):
        return None
    if not first.startswith('#!'):
        return None
    return 'python' if 'python' in first else 'shell'


def python_lines(text):
    """(line number, text) for each comment and docstring line."""
    found = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            found.append((token.start[0], token.string))
    with warnings.catch_warnings():
        # Don't print a warning about an invalid escape in the file being
        # read, because this script only lists comments.
        warnings.simplefilter('ignore', SyntaxWarning)
        tree = ast.parse(text)
    holders = [tree] + [node for node in ast.walk(tree) if isinstance(
        node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    for holder in holders:
        body = holder.body
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            start = body[0].lineno
            source = text.splitlines()[start - 1:body[0].end_lineno]
            found.extend((start + offset, line.strip())
                         for offset, line in enumerate(source))
    return sorted(found)


def shell_lines(text):
    """(line number, text) for each whole-line comment after the shebang."""
    return [(number, line.strip())
            for number, line in enumerate(text.splitlines(), 1)
            if line.lstrip().startswith('#')
            and not (number == 1 and line.startswith('#!'))]


def tracked(paths):
    """The git-tracked files under `paths` (all of them when empty)."""
    result = subprocess.run(['git', 'ls-files', '-z', '--', *paths],
                            capture_output=True, text=True, check=True)
    return [Path(name) for name in result.stdout.split('\0') if name]


def main(arguments):
    pattern = None
    if '--grep' in arguments:
        index = arguments.index('--grep')
        if index + 1 >= len(arguments):
            print(USAGE, file=sys.stderr)
            return 2
        try:
            pattern = re.compile(arguments[index + 1], re.IGNORECASE)
        except re.error as error:
            print(f"bad --grep regex: {error}", file=sys.stderr)
            return 2
        arguments = arguments[:index] + arguments[index + 2:]
    if any(argument.startswith('-') for argument in arguments):
        print(USAGE, file=sys.stderr)
        return 2
    missing = [argument for argument in arguments
               if not Path(argument).exists()]
    if missing:
        # Exit with an error for a wrong path, because an empty listing
        # would read as "no comments".
        print(f"no such file or directory: {', '.join(missing)}",
              file=sys.stderr)
        return 2
    files = [Path(argument) for argument in arguments
             if Path(argument).is_file()]
    directories = [argument for argument in arguments
                   if not Path(argument).is_file()]
    if directories or not arguments:
        try:
            files += tracked(directories)
        except (OSError, subprocess.CalledProcessError):
            print("listing tracked files needs a git checkout; name the "
                  "files to read instead", file=sys.stderr)
            return 2
    for path in files:
        kind = kind_of(path)
        if kind is None:
            continue
        try:
            text = path.read_text(encoding='utf-8')
            lines = python_lines(text) if kind == 'python' else shell_lines(text)
        except (OSError, UnicodeDecodeError, SyntaxError,
                tokenize.TokenError) as error:
            print(f"{path}: skipped, {error}", file=sys.stderr)
            continue
        for number, line in lines:
            if pattern is None or pattern.search(line):
                print(f"{path}:{number}: {line}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
