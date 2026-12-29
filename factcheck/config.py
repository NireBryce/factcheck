"""factcheck's config file: scopes, each check's settings, disabled checks
and plugins.

The file is TOML, read with the standard library's `tomllib`. YAML, or JSON
with comments, would need a dependency, and plain JSON has no comments to
say why a setting has its value. The file is normally
`<root>/.agents/factcheck`, beside the skills directory. `find` looks there
first, then at the other paths in `CONFIG_FILES`: the dotted name, and
either name inside a directory (issue #178). The file was originally
`factcheck.toml` at the root, and that name is still read when none of the
others exists, so a repository can upgrade factcheck without moving its
config in the same change (issue #21).

A scope is a named list of root-relative glob patterns resolving to the
markdown files a check scans. Checks read their scope by name, so a repo
defines each list once: `docs` for the checks that read what docs claim,
and `pages` for the checks on a page's own layout.

Patterns are matched by `globs.glob_regex`, which the `rules` check uses
too: `**/` is zero or more directories, `**` is anything, `*` and `?` stay
inside one segment, `{a,b}` alternates, brackets are literal.
`[scopes] exclude` drops paths from every scope, and a per-scope
`<name>-exclude` from one; an exclude wins over any include.

A scope follows two rules. A check that globs a directory itself applies
the first one with `without_symlinks`:

- **Symlinks are never returned.** Repositories keep symlinks such as
  `CLAUDE.md -> AGENTS.md` so each tool finds a file under the name it
  looks for. Scanned as documents, the same text would be read under
  both names, and the `restatement` check would report the file as a
  copy of itself.
- **`.git` is never returned.** `Path.rglob` would otherwise descend
  into it.

All configuration is optional: a scope the config does not define,
including every scope when there is no config file, defaults to every
non-symlink markdown file under the root (`**/*.md`). Git-ignored files
are not excluded, so add a dependency directory to `[scopes] exclude`.
"""
import os
import tomllib
from pathlib import Path, PurePosixPath

from . import oldnames
from .globs import glob_regex
from .textfile import NotText, read_text

CONFIG_FILE = '.agents/factcheck'
LEGACY_CONFIG_FILE = 'factcheck.toml'
# Every path the config file may have under the root, in the order `find`
# tries them.
CONFIG_FILES = (
    CONFIG_FILE, '.agents/.factcheck',
    *(f'{directory}/{name}'
      for directory in ('.agents/factcheck', '.agents/.factcheck',
                        'factcheck', '.factcheck')
      for name in ('factcheck', '.factcheck')),
    LEGACY_CONFIG_FILE)
DEFAULT_SCOPE = ['**/*.md']


class Config:
    """The parsed config a check receives as `cfg`. `root` is the
    repository root (a Path), `data` the parsed TOML as a dict, and
    `source` the file it was read from, or None when there was none.
    Checks read their settings with `section(name)` and their files with
    `scope(name)`. A name that a section or scope had before
    (oldnames.py) is read as its new one, in the config and in a call."""
    def __init__(self, root, data=None, source=None):
        self.root = root
        self.data = self._with_new_names(data or {}, source)
        # Where the data was parsed from, when it came from a file.
        self.source = source

    @staticmethod
    def _with_new_names(data, source):
        """`data` with the old names of sections and scopes replaced.
        Raises ConfigError when it has both names of one, because either
        could be the one that is meant."""
        data, both = oldnames.renamed(data, oldnames.OLD)
        problems = [f"[{old}] is the old name of [{new}]"
                    for old, new in both]
        if isinstance(data.get('scopes'), dict):
            scopes, both = oldnames.renamed(data['scopes'], oldnames.SCOPES)
            data['scopes'] = scopes
            problems += [f"[scopes] {old} is the old name of {new}"
                         for old, new in both]
        if problems:
            raise ConfigError(f"{source or 'config'}: {'; '.join(problems)}, "
                              f"and the config has both; keep one")
        return data

    def section(self, name):
        """The `[name]` table, or {} when the config has none. Every
        setting is optional, so checks give a default for each key they
        read."""
        return self.data.get(oldnames.current(name)) or {}

    def scope(self, name):
        """The files scope `name` resolves to: sorted, deduplicated, no
        symlinks, nothing under .git, nothing an exclude claims."""
        name = oldnames.SCOPES.get(name, name)
        scopes = self.data.get('scopes', {})
        includes = [glob_regex(pattern)
                    for pattern in scopes.get(name, DEFAULT_SCOPE)]
        excludes = [glob_regex(pattern)
                    for pattern in scopes.get('exclude', [])]
        excludes += [glob_regex(pattern)
                     for pattern in scopes.get(f'{name}-exclude', [])]
        out = {}
        for rel_posix, path in self._files():
            if any(rx.match(rel_posix) for rx in excludes):
                continue
            if any(rx.match(rel_posix) for rx in includes):
                out[rel_posix] = path
        return [out[rel] for rel in sorted(out)]

    def _files(self):
        """(repo-relative posix path, Path) for every regular file under
        the root that is not a symlink, without entering `.git` or a
        symlinked directory. Pruning `.git` during the walk, instead of
        filtering its files out afterwards, is what keeps a scope cheap:
        in a repository with history, most files on disk are under it."""
        for directory, subdirs, files in os.walk(self.root):
            subdirs[:] = [name for name in subdirs if name != '.git'
                          and not os.path.islink(
                              os.path.join(directory, name))]
            rel_dir = PurePosixPath(
                Path(directory).relative_to(self.root).as_posix())
            for name in files:
                full = os.path.join(directory, name)
                if name == '.git' or os.path.islink(full) \
                        or not os.path.isfile(full):
                    continue
                yield (rel_dir / name).as_posix(), Path(full)

    def disabled(self):
        """Check names switched off in `[checks] disabled = [...]`. A repo
        disables a check whose convention it does not follow. The CLI
        reports a name here that is no check as an error."""
        return set(self.section('checks').get('disabled', []))


def without_symlinks(paths, under):
    """`paths`, sorted, minus any that is a symlink or lies inside a
    symlinked directory between `under` and the file: the rule the scopes
    follow (Config._files), for a check that globs a directory itself. A
    symlinked page, such as a README.md pointing at an index, would
    otherwise be read twice."""
    kept = []
    for path in paths:
        current = Path(under)
        for part in path.relative_to(under).parts:
            current = current / part
            if current.is_symlink():
                break
        else:
            kept.append(path)
    return sorted(kept)


class ConfigError(ValueError):
    """The config file cannot be used: an explicit path that names no
    file, or text that is not valid TOML. The CLI prints it and exits 2."""


def find(root):
    """The config file of `root`: the first of CONFIG_FILES that is a file,
    or None when there is none."""
    return next((root / name for name in CONFIG_FILES
                 if (root / name).is_file()), None)


def new_file(root):
    """Where to create a config file for a `root` that has none: at
    CONFIG_FILE, or inside it when that is already a directory."""
    path = root / CONFIG_FILE
    return path / 'factcheck' if path.is_dir() else path


def load(root, path=None):
    """Config for `root`: `path` if given, else the file `find` returns.
    With no `path`, a missing file is not an error, because everything has
    a default. A `path` that names no file is a ConfigError: running on
    defaults would check the repository against settings nobody chose. A
    file that is not valid TOML is a ConfigError naming the file and the
    parser's message."""
    if path and not Path(path).is_file():
        raise ConfigError(f"--config {path}: no such file")
    source = Path(path) if path else find(root)
    if source is None:
        return Config(root)
    try:
        data = tomllib.loads(read_text(source))
    except NotText as error:
        raise ConfigError(str(error)) from None
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{source}: not valid TOML: {error}") from None
    return Config(root, data, source=source)
