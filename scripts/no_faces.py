#!/usr/bin/env python3
"""Fails when a kaomoji or a text face is in a commit message or PR body.

  no_faces.py message <file>      a commit message or PR body file

AGENTS.md ("Kaomoji and emoji go in the transcript only") has agents use
kaomoji in chat and keep them out of anything read without the
conversation. Files are checked by factcheck's bundled `no-faces` check,
which this repo turns on in `.agents/factcheck`; this script covers the
two texts that are not files, using the same definition of a face
(`factcheck/bundled/no_faces.py` says what counts). Lines starting with
`#` are skipped, since git strips them from a commit message, and so is
a line containing `no-faces: allow`.

Exit status: 0 nothing found, 1 a face found, 2 usage error.

Run by .githooks/commit-msg on the message and by `scripts/ship.py pr` on
the body (which imports `faces_in_text` from here).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from factcheck.bundled.no_faces import faces_in_text  # noqa: E402


def cmd_message(path):
    hits = faces_in_text(pathlib.Path(path).read_text(encoding="utf-8"),
                         skip_comments=True)
    for number, face in hits:
        print(f"{path}:{number}: {face}")
    return len(hits)


def main(argv):
    if argv[:1] != ["message"] or len(argv) != 2:
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        print("files: `python3 -m factcheck no-faces`", file=sys.stderr)
        return 2
    found = cmd_message(argv[1])
    if found:
        sys.stdout.flush()  # the list first: the summary below says "above"
        print(f"\nno-faces: {found} kaomoji or text face(s) above. They"
              " belong in the chat transcript only (AGENTS.md, Conventions).",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
