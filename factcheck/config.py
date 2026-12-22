"""factcheck's config file: scopes, per-check bindings, disabled checks,
plugins.

The file is TOML (stdlib `tomllib`): hand-editable, comments allowed, and
the only config language the stdlib-only rule permits -- YAML or JSON
with comments would need a dependency, and plain JSON has no comments
for the why-lines every non-obvious binding needs. It lives at
`<root>/.agents/factcheck`, beside the skills directory that already
uses that path. The file was originally `factcheck.toml` at the root,
and that name is still read when `.agents/factcheck` is absent, so a
repository can upgrade factcheck without moving its config in the same
change (issue #21).

A scope is a named list of root-relative glob patterns resolving to the
markdown files a check scans. Checks read their scope by name, so a repo
composes them once (`docs` for claim checks, `pages` for the page-shape
checks) instead of each check re-deriving its file list.

Patterns match with the one glob translation the repo has
(`globs.glob_regex`, the same one rule files use): `**/` is zero or more
directories, `**` is anything, `*` and `?` stay inside one segment,
`{a,b}` alternates, brackets are literal. `[scopes] exclude` drops paths
from every scope, and a per-scope `<name>-exclude` from one; an exclude
wins over any include.

The walker enforces two rules, which every check that reads a scope
gets; a check that globs a directory itself applies the first with
`without_symlinks`:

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

from .globs import glob_regex
from .textfile import NotText, read_text

CONFIG_FILE = '.agents/factcheck'
LEGACY_CONFIG_FILE = 'factcheck.toml'
DEFAULT_SCOPE = ['**/*.md']


class Config:
    """The parsed config a check receives as `cfg`. `root` is the
    repository root (a Path), `data` the parsed TOML as a dict, and
    `source` the file it was read from, or None when there was none.
    Checks read their settings with `section(name)` and their files with
    `scope(name)`."""
    def __init__(self, root, data=None, source=None):
        self.root = root
        self.data = data or {}
        # Where the data was parsed from, when it came from a file.
        self.source = source

    def section(self, name):
        """The `[name]` table, or {} -- checks read their bindings out of
        their own section and every binding is optional."""
        return self.data.get(name) or {}

    def scope(self, name):
        """The files scope `name` resolves to: sorted, deduplicated, no
        symlinks, nothing under .git, nothing an exclude claims."""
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
        """Check names switched off in `[checks] disabled = [...]`. Used
        where a check's convention isn't this repo's -- a disabled check is
        a decision recorded in the config, not a silent gap. The names are
        validated where checks dispatch: an unknown one is an error."""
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


def load(root, path=None):
    """Config for `root`: `path` if given, else `<root>/.agents/factcheck`,
    else the legacy root-level `factcheck.toml`. With no `path`, a missing
    file is not an error, because everything has a default. A `path` that
    names no file is a ConfigError: running on defaults would check the
    repository against settings nobody chose. A file that is not valid
    TOML is a ConfigError naming the file and the parser's message."""
    if path and not Path(path).is_file():
        raise ConfigError(f"--config {path}: no such file")
    candidates = ([Path(path)] if path else
                  [root / CONFIG_FILE, root / LEGACY_CONFIG_FILE])
    for candidate in candidates:
        if candidate.is_file():
            try:
                data = tomllib.loads(read_text(candidate))
            except NotText as error:
                raise ConfigError(str(error)) from None
            except tomllib.TOMLDecodeError as error:
                raise ConfigError(
                    f"{candidate}: not valid TOML: {error}") from None
            return Config(root, data, source=candidate)
    return Config(root)
