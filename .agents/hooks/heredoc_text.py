#!/usr/bin/env python3
"""Leaves out the here-documents of a shell command that nothing runs, for
git-guard-pretooluse.sh.

The guard searches the text of a command, so a commit message, a page or a
Python script that mentions `git checkout -f` looks like that command. A
here-document can also be code, as in `bash <<EOF`. This script removes the
body of one, with its `<<'EOF'` and the line that ends it, only when all of
these hold:

- The word that ends it is quoted (`<<'EOF'`). Otherwise the shell runs
  each `$(...)` in the body.
- One of the READERS reads it, which stand at the end of their line, alone
  or after `&&`, `||` or `;`. Only `|| exit` can follow the word.
- For `cat`, `tee` and Python, the rest of the command starts no shell and
  nothing else that runs a text (RUNS_TEXT), and does not start the file
  that `cat` or `tee` writes.
- Where Python can run the body, it has no word that starts a program or
  runs a text (STARTS_PROGRAM).

The `<<'EOF'` goes too, because a reader of the result would take the lines
after it for the body.

It copies everything else as it is, and the guard reads it as before. A
script file that a command runs is not read either, so a body that ends up in
one is no less visible than the file.

Usage: heredoc_text.py < command    prints the command without those bodies.
Tests: tests/test_hooks_heredoc_text.py.
"""
import re
import sys

OPENER = re.compile(
    r"(?P<quoted><<(?P<dash>-?)[ \t]*(?P<quote>['\"])(?P<word>\w+)(?P=quote))"
    r"(?:[ \t]*\|\|[ \t]*exit(?:[ \t]+[0-9]+)?)?[ \t]*$")
# Arguments without a separator, a substitution or another redirect of the input.
ARGUMENTS = r"(?:[ \t]+[^ \t|;&()`<]+)*"
MESSAGE = re.compile(
    r"(?:(?:\S*/)?ship\.py[ \t]+commit" + ARGUMENTS
    + r"|git(?:[ \t]+-C[ \t]+[^ \t|;&()`<]+)?[ \t]+commit" + ARGUMENTS
    + r"[ \t]+(?:-F[ \t]*-|--file[= ]-)" + ARGUMENTS
    + r"|gh[ \t]+(?:pr|issue|release)" + ARGUMENTS
    + r"[ \t]+(?:--body-file|--notes-file|-F)[= ]-" + ARGUMENTS + r")[ \t]*")
WRITER = re.compile(r"(?:cat|tee)" + ARGUMENTS + r"[ \t]*")
PYTHON = re.compile(
    r"(?:[A-Za-z_]\w*=[^ \t|;&()`<]*[ \t]+)*python3?(?:[ \t]+-[A-Za-z]+)*"
    r"(?:[ \t]+-" + ARGUMENTS + r")?[ \t]*")
READERS = (MESSAGE, WRITER, PYTHON)

RUNS_TEXT = re.compile(
    r"(?:^|[\s;&|(`'\"/])(?:ba|z|da|k|fi)?sh(?=[\s;&|)'\"]|$)"
    r"|(?<![\w.-])(?:source|eval|exec|xargs|parallel|ssh|chmod|perl|ruby|node|make|just)(?![\w-])"
    r"|(?:^|[\s;&|(])\.[ \t]", re.M)
STARTS_PROGRAM = re.compile(
    r"\bsubprocess\b|popen|\b(?:system|exec\w*|spawn\w*|posix_spawn\w*|eval|getattr)\s*\("
    r"|\bimport\b.*\b(?:system|exec\w*|spawn\w*|posix_spawn\w*|\*)"
    r"|__import__|\b(?:importlib|runpy|pty|pexpect|ctypes)\b", re.I)


def is_open(text):
    """Whether `text` ends inside quotes or a comment."""
    quote, position = "", 0
    while position < len(text):
        sign = text[position]
        if quote:
            if sign == "\\" and quote == '"':
                position += 1
            elif sign == quote:
                quote = ""
        elif sign == "\\":
            position += 1
        elif sign in "'\"":
            quote = sign
        elif sign == "#" and (position == 0 or text[position - 1] in " \t\n;&|()"):
            end = text.find("\n", position)
            if end < 0:
                return True
            position = end
        position += 1
    return bool(quote)


def end_of_body(lines, start, word, tabs):
    """The index of the line that ends the here-document, or None."""
    for index in range(start, len(lines)):
        if (lines[index].lstrip("\t") if tabs else lines[index]) == word:
            return index
    return None


def starts_written_file(writer, rest):
    """Whether `rest` has a file that `writer` writes where a command starts."""
    names = [word.lstrip(">").strip("'\"").rsplit("/", 1)[-1]
             for word in writer.split()[1:] if word.lstrip(">")]
    return any(re.search(r"(?:^|[;&|(])[ \t]*[^\s;&|]*" + re.escape(name)
                         + r"(?=['\"\s;&|)]|$)", rest, re.M)
               for name in names)


def is_text(reader, body, rest):
    """Whether nothing runs `body`, which `reader` reads. `rest` is the
    command without the body."""
    if MESSAGE.fullmatch(reader):
        return True
    if RUNS_TEXT.search(rest):
        return False
    if WRITER.fullmatch(reader):
        if starts_written_file(reader, rest):
            return False
        python = re.search(r"python|\.py\b", rest)
    else:
        python = True
    return not (python and STARTS_PROGRAM.search(body))


def strip(command):
    """`command` without the bodies that nothing runs."""
    lines, kept, index = command.split("\n"), [], 0
    while index < len(lines):
        line = lines[index]
        index += 1
        before = "\n".join(kept)
        kept.append(line)
        opener = OPENER.search(line)
        if not opener or line.count("<<") != 1 or before.endswith("\\"):
            continue
        head = line[:opener.start()]
        reader = re.split(r"&&|\|\||;", head)[-1].strip()
        end = end_of_body(lines, index, opener["word"], opener["dash"])
        if end is None:
            return command      # the shell reads to the end of the command
        rest = "\n".join([*kept, *lines[end + 1:]])
        body = "\n".join(lines[index:end])
        if (any(pattern.fullmatch(reader) for pattern in READERS)
                and not is_open(f"{before}\n{head}")
                and is_text(reader, body, rest)):
            kept[-1] = head.rstrip() + line[opener.end("quoted"):]
            index = end + 1
        else:
            # A body that stays is no place to look for another opener.
            kept += lines[index:end + 1]
            index = end + 1
    return "\n".join(kept)


if __name__ == "__main__":
    sys.stdout.write(strip(sys.stdin.read()))
