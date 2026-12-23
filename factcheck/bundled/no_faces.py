"""no-faces: no kaomoji or text face in a git-tracked file. A bundled
plugin, off unless `[plugins] bundled` lists `no-faces`.

It is for repos whose agents use kaomoji in chat and must keep them out of
anything read without the conversation: files, commit messages and PR
bodies. The check reads the files. `faces_in_text` applies the same test to
a single text, so a commit-msg hook or a PR-body check can call it.

What counts as a face:

- kaomoji: a whitespace-separated token of 3 or more characters with at
  least 2 characters from the glyph set. The minimum is 2 so that a single
  degree sign or middle dot in prose passes.
- ASCII face: a standalone token matching the ASCII pattern. Standalone
  means whitespace or the start of the line before it, and whitespace,
  the end of the line or `. , ! ?` after it, so `x: (y)`, URLs and
  `${var:-default}` do not match.
- shrug: the shrug kaomoji, whose ASCII arms touch the face with no space.

Reversed faces, `8` as eyes and `0` as eyes are left out of the default
pattern: on 2026-12-07 they matched over 600 lines of code (`];` in bash,
`do:`, `0.0`, `80`) in the repo this came from, and no face.

A line containing the allow marker (default `no-faces: allow`) is
skipped, for text that has to show a face. Files that are made of faces,
such as this module, go in `exempt`. Emoji are not checked: repos use
some on purpose. Each face is a hard finding. The check needs git, because
it reads only tracked files.

Config (`[no-faces]`), every key optional:

    [no-faces]
    exempt = ["factcheck/bundled/no_faces.py"]  # globs, as scopes use
    glyphs = "..."            # replaces the kaomoji glyph set
    ascii-faces = "..."       # replaces the ASCII face regex (group 1 = face)
    allow-marker = "no-faces: allow"

Adapted from nixos-configs' flake/scripts/no_faces.py.
"""
import re

from ..findings import Finding
from ..gitfiles import tracked_files
from ..globs import glob_regex
from ..registry import check
from ..textfile import read_text, split_lines

ALLOW_MARKER = "no-faces: allow"

# Characters kaomoji are built from that prose and code almost never use.
# ASCII punctuation is left out: it is too common to count on its own.
FACE_GLYPHS = (
    "ツシノﾉヽ乂ლ"        # kana and arms
    "ω∀Дд▽△□ロ益皿"  # mouths
    "°º・･◕◔●•◉ʘ"  # eyes
    "ಠ≧≦＾˘ᴗᵕ✧☆★"  # eyes
    "￣¬╥ಥ"                          # eyes
    "‿﹏︿ε３"                    # mouths
    "╯╰┻┳━┐┌╮╭︵"  # arms, tables
    "｡ﾟ✿♡❤"                    # decoration
    "（）＿＼／；´"        # full-width and accents
)

ASCII_FACES = (
    r"(?:(?<=\s)|^)("
    r"[:;=][-'^o]?[)(\]\[DPpO03/\\|*]"   # :) :-( ;D =P :/ :3 :|
    r"|\^[_.^o-]?\^"                      # ^_^ ^^ ^.^
    r"|[>xX][_.][<xX]"                    # >_< x_x
    r"|[oO][_.][oO]"                      # o_O O.o
    r"|[-T;][_.][-T;]"                    # -_- T_T ;_;
    r"|<3|XD|xD"
    r")(?=$|[\s.,!?])"
)
SHRUG = re.compile("¯\\\\_\\(.{1,3}\\)_/¯")

SEE = ("kaomoji and text faces belong in the chat transcript only; remove "
       "it, or end a line that has to show one with `no-faces: allow`")


class Faces:
    """The patterns that decide what counts as a face, for one
    configuration."""

    def __init__(self, glyphs=FACE_GLYPHS, ascii_faces=ASCII_FACES,
                 allow_marker=ALLOW_MARKER):
        self.glyphs = frozenset(glyphs)
        self.ascii_faces = re.compile(ascii_faces)
        self.allow_marker = allow_marker

    def in_line(self, line):
        """Every face in one line of text, in the order found."""
        if self.allow_marker and self.allow_marker in line:
            return []
        found = [match.group(0) for match in SHRUG.finditer(line)]
        for token in line.split():
            glyphs = sum(char in self.glyphs for char in token)
            if len(token) >= 3 and glyphs >= 2 and token not in found:
                found.append(token)
        found += [match.group(1)
                  for match in self.ascii_faces.finditer(line)]
        return found

    def in_text(self, text, skip_comments=False):
        """[(line number, face)] for a whole text. `skip_comments` skips
        lines starting with `#`, which git strips from a commit
        message."""
        hits = []
        for number, line in enumerate(split_lines(text), 1):
            if skip_comments and line.startswith("#"):
                continue
            hits += [(number, face) for face in self.in_line(line)]
        return hits


DEFAULT = Faces()


def faces_in(line):
    """Every face in one line, by the default set."""
    return DEFAULT.in_line(line)


def faces_in_text(text, skip_comments=False):
    """[(line number, face)] for a whole text, by the default set."""
    return DEFAULT.in_text(text, skip_comments)


def from_config(cfg):
    """The Faces `[no-faces]` describes; defaults for the keys it omits."""
    section = cfg.section('no-faces')
    return Faces(section.get('glyphs', FACE_GLYPHS),
                 section.get('ascii-faces', ASCII_FACES),
                 section.get('allow-marker', ALLOW_MARKER))


@check('no-faces', order=190,
       reads={'no-faces': ('glyphs', 'ascii-faces', 'allow-marker',
                           'exempt')})
def check_no_faces(root, cfg):
    faces = from_config(cfg)
    exempt = [glob_regex(pattern)
              for pattern in cfg.section('no-faces').get('exempt', [])]
    findings = []
    for rel in tracked_files(root):
        if any(rx.match(rel) for rx in exempt):
            continue
        path = root / rel
        if path.is_symlink() or not path.is_file():
            continue  # a link's target is checked as its own file
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            continue  # binary
        for number, face in faces.in_text(text):
            findings.append(Finding('FACE', f'{rel}:{number}', face,
                                    see=SEE))
    return findings
