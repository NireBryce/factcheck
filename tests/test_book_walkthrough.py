"""Runs every book chapter that has walk-through blocks, and compares each
command's output with the output the chapter prints.

Each chapter runs on its own, in an empty temporary directory. A chapter
marks its blocks with HTML comments, which mdBook and GitHub
render as nothing. Each comment applies to the fenced block after it:

    <!-- walkthrough: run -->        a console block: every line starting
                                     with `$ ` is a command, and the lines
                                     under it are its expected output
    <!-- walkthrough: file PATH -->  the block is the whole content of
                                     PATH, relative to the current
                                     directory

Commands run under bash in a temporary directory, one at a time, with
stderr merged into stdout and this checkout's `bin/` first on PATH, so
`factcheck` is the checkout's own command. `cd DIR` and `echo $?` are
handled by the runner, because each command runs in a new shell.
A fenced block with no comment before it, such as an install command, is
not run.
"""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
CHAPTERS = REPO / 'book' / 'src'
DIRECTIVE = re.compile(r'^<!--\s*walkthrough:\s*(.*?)\s*-->\s*$')
FENCE = re.compile(r'^(`{3,})')
IDENTITY = {
    'GIT_AUTHOR_NAME': 'walkthrough', 'GIT_AUTHOR_EMAIL': 'walk@example.invalid',
    'GIT_COMMITTER_NAME': 'walkthrough',
    'GIT_COMMITTER_EMAIL': 'walk@example.invalid',
}


class ChapterError(Exception):
    """A walkthrough comment the runner cannot use."""


def blocks(text):
    """[(line number, directive, block lines)] for every marked block."""
    lines = text.splitlines()
    found = []
    index = 0
    while index < len(lines):
        match = DIRECTIVE.match(lines[index])
        if not match:
            index += 1
            continue
        directive_line = index + 1
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        fence = FENCE.match(lines[index]) if index < len(lines) else None
        if not fence:
            raise ChapterError(
                f"line {directive_line}: a walkthrough comment must be "
                f"followed by a fenced block")
        body = []
        index += 1
        while index < len(lines) and lines[index].strip() != fence.group(1):
            body.append(lines[index])
            index += 1
        if index == len(lines):
            raise ChapterError(f"line {directive_line}: the fenced block never closes")
        index += 1
        found.append((directive_line, match.group(1), body))
    return found


def commands(body):
    """[(command, [expected output lines])] from a console block."""
    steps = []
    for line in body:
        if line.startswith('$ '):
            steps.append((line[2:], []))
        elif not steps:
            raise ChapterError(f"output before any command: {line!r}")
        else:
            steps[-1][1].append(line)
    return steps


def run_chapter(text, workdir):
    """Runs every marked block of `text` in `workdir`; returns one message
    per command whose output differs from the chapter's."""
    # COLUMNS is the width the grouped layout wraps to.
    env = {**os.environ, **IDENTITY, 'COLUMNS': '80',
           'PATH': f"{REPO / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"}
    cwd = pathlib.Path(workdir)
    status = 0
    mismatches = []
    for line_number, directive, body in blocks(text):
        kind, _, argument = directive.partition(' ')
        if kind == 'file' and argument:
            target = cwd / argument
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('\n'.join(body) + '\n')
            continue
        if kind != 'run' or argument:
            raise ChapterError(f"line {line_number}: unknown walkthrough "
                               f"comment {directive!r}")
        for command, expected in commands(body):
            if command.startswith('cd '):
                cwd = cwd / command[3:].strip()
                output = ''
            elif command == 'echo $?':
                output = f'{status}\n'
            else:
                result = subprocess.run(
                    ['bash', '-c', command], cwd=cwd, env=env, text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                status = result.returncode
                output = result.stdout
            if output.splitlines() != expected:
                mismatches.append(
                    f"block at line {line_number}, `{command}`:\n"
                    f"  chapter: {expected!r}\n  printed: {output.splitlines()!r}")
    return mismatches


def unrun_console_blocks(text):
    """Line numbers of `console` blocks with no `walkthrough: run` comment
    directly above them (blank lines allowed between). Every `console`
    block in the book shows commands with their output, so one that the
    test does not run, such as one under a misspelled comment, could
    show output the current factcheck no longer prints."""
    lines = text.splitlines()
    unrun = []
    for index, line in enumerate(lines):
        if not line.startswith('```console'):
            continue
        above = index - 1
        while above >= 0 and not lines[above].strip():
            above -= 1
        if above < 0 or lines[above].strip() != '<!-- walkthrough: run -->':
            unrun.append(index + 1)
    return unrun


class Walkthrough(unittest.TestCase):
    def run_text(self, text):
        with tempfile.TemporaryDirectory() as workdir:
            return run_chapter(text, workdir)

    def executable_chapters(self):
        return [chapter for chapter in sorted(CHAPTERS.glob('*.md'))
                if blocks(chapter.read_text())]

    def test_chapter_output_matches_what_factcheck_prints(self):
        for chapter in self.executable_chapters():
            with self.subTest(chapter=chapter.name):
                mismatches = self.run_text(chapter.read_text())
                self.assertEqual(mismatches, [], '\n'.join(mismatches))

    def test_walkthrough_chapters_are_found(self):
        names = [chapter.name for chapter in self.executable_chapters()]
        self.assertIn('walkthrough.md', names)

    def test_every_console_block_in_the_book_is_run(self):
        for chapter in sorted(CHAPTERS.glob('*.md')):
            with self.subTest(chapter=chapter.name):
                self.assertEqual(unrun_console_blocks(chapter.read_text()), [])

    def test_console_block_under_a_misspelled_comment_is_reported(self):
        text = ('<!-- walkthough: run -->\n```console\n$ true\n```\n\n'
                '<!-- walkthrough: run -->\n\n```console\n$ true\n```\n')
        self.assertEqual(unrun_console_blocks(text), [2])

    def test_wrong_output_is_reported(self):
        text = ('<!-- walkthrough: file a.md -->\n```md\n# A\n\n[b](b.md)\n```\n\n'
                '<!-- walkthrough: run -->\n```console\n'
                '$ git init -q\n$ factcheck links\ncheck: no findings\n```\n')
        mismatches = self.run_text(text)
        self.assertEqual(len(mismatches), 1)
        self.assertIn('BROKEN LINK', mismatches[0])

    def test_matching_output_passes(self):
        text = ('<!-- walkthrough: run -->\n```console\n'
                '$ mkdir sub\n$ cd sub\n$ false\n$ echo $?\n1\n$ pwd | sed "s|.*/||"\nsub\n```\n')
        self.assertEqual(self.run_text(text), [])

    def test_unknown_comment_is_an_error(self):
        text = '<!-- walkthrough: execute -->\n```console\n$ true\n```\n'
        with self.assertRaises(ChapterError):
            self.run_text(text)

    def test_comment_without_a_block_is_an_error(self):
        with self.assertRaises(ChapterError):
            self.run_text('<!-- walkthrough: run -->\nprose\n')


if __name__ == '__main__':
    unittest.main()
