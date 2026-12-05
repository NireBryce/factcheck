"""Loading out-of-tree check modules.

A plugin is any Python module that imports `factcheck.registry` and
decorates functions with `@check(...)` at import time -- the same
side-effect-registration the built-in checks use. Config lists them by
repo-relative path:

    [plugins]
    load = ["plugins/my-roster.py"]

Each is loaded by file path with a `factcheck_plugin_<stem>` module name,
so re-running against the same config replaces that plugin's checks (the
registry's module+qualname rule) instead of asserting -- the property that
lets callers exec the tool afresh per invocation.

`[plugins] paths` lists repo-relative directories put on sys.path once,
before any plugin loads, so plugins can import code the consuming repo
keeps elsewhere (a parser shared between a plugin and a script) without
each editing sys.path itself:

    [plugins]
    paths = ["scripts/lib"]
    load  = ["plugins/my-checks.py"]

A listed directory that doesn't exist is a PluginConfigError naming it,
which the CLI reports and exits 2 on.
"""
import importlib.util
import sys


class PluginConfigError(ValueError):
    """`[plugins]` names something that isn't there, or isn't shaped
    the way the key needs."""


def add_paths(cfg):
    """Put each `[plugins] paths` directory on sys.path, first in list
    order, once each. A relative entry resolves against the root; an
    absolute one is used as given. Raises PluginConfigError for a value
    that isn't a list of strings, or an entry that isn't a directory.
    Each plugin's own directory is inserted after these as it loads, so
    a module beside a plugin shadows a same-named one in `paths`."""
    listed = cfg.section('plugins').get('paths', [])
    if not (isinstance(listed, list)
            and all(isinstance(rel, str) for rel in listed)):
        raise PluginConfigError(
            f"[plugins] paths must be a list of strings, got {listed!r}")
    dirs = []
    for rel in listed:
        path = (cfg.root / rel).resolve()
        if not path.is_dir():
            raise PluginConfigError(
                f"[plugins] paths: {rel!r} is not a directory under "
                f"{cfg.root}")
        dirs.append(str(path))
    for entry in reversed(dirs):
        if entry in sys.path:
            sys.path.remove(entry)
        sys.path.insert(0, entry)


def load(cfg):
    """Load every plugin in `[plugins] load`, in order, path relative to
    the config's root, after putting `[plugins] paths` on sys.path. The
    plugin's own directory goes on sys.path first, so a multi-file
    plugin can import its sibling modules."""
    add_paths(cfg)
    for rel in cfg.section('plugins').get('load', []):
        path = (cfg.root / rel).resolve()
        sys.path.insert(0, str(path.parent))
        name = 'factcheck_plugin_' + path.stem.replace('-', '_')
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
