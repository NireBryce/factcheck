"""Loads check modules that live outside this package.

A plugin is any Python module that imports `factcheck.registry` and
decorates functions with `@check(...)` at import time, which is how the
built-in checks register too. Config lists them by repo-relative or
absolute path:

    [plugins]
    load = ["plugins/my-roster.py"]

Each is loaded by file path under the module name
`factcheck_plugin_<stem>`. Loading the same plugin again in one process,
as a test suite does, therefore replaces its checks (the registry's
module+qualname rule) instead of failing the duplicate-name assertion.

`[plugins] paths` lists repo-relative directories put on sys.path once,
before any plugin loads, so plugins can import code the consuming repo
keeps elsewhere (a parser shared between a plugin and a script) without
each editing sys.path itself:

    [plugins]
    paths = ["scripts/lib"]
    load  = ["plugins/my-checks.py"]

A listed directory that doesn't exist is a PluginConfigError naming it,
which the CLI reports and exits 2 on.

`[plugins] bundled` turns on plugins that ship with factcheck, by the
name of the check each registers (`factcheck.bundled` says what they
are). They are imported with the built-in checks, so this module only
checks the names: a name that is no bundled check is a PluginConfigError,
like a missing `paths` directory.

    [plugins]
    bundled = ["contents", "dates", "siblings"]
"""
import importlib.util
import json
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


def check_bundled(cfg):
    """Raises PluginConfigError when `[plugins] bundled` is not a list of
    bundled check names, or when the config sets a bundled plugin's key
    (`bundled.OWN_KEYS`) while that plugin is listed neither there nor
    in `[checks] disabled` and no other check that reads the key
    (`bundled.ALSO_READ_BY`) is on."""
    from . import bundled, checks, registry  # noqa: F401  (registers them)
    listed = cfg.section('plugins').get('bundled', [])
    if not (isinstance(listed, list)
            and all(isinstance(name, str) for name in listed)):
        raise PluginConfigError(
            f"[plugins] bundled must be a list of strings, got {listed!r}")
    known = registry.bundled_names()
    unknown = sorted(set(listed) - set(known))
    if unknown:
        raise PluginConfigError(
            f"[plugins] bundled: no bundled plugin named "
            f"{', '.join(map(repr, unknown))}; the bundled plugins are "
            f"{', '.join(known)}")
    # A plugin listed in `[checks] disabled` is off on purpose, so its
    # settings may stay.
    orphaned = bundled.orphaned_keys(cfg, set(listed) | cfg.disabled())
    if orphaned:
        # Suggest only the plugin that owns the key. Turning on another
        # plugin that reads it would also make the key used, but it would
        # add checks the config never asked for.
        names = sorted({owners[0] for owners, _, _ in orphaned})
        keys = ', '.join(f"[{section}] {key}"
                         for _, section, key in orphaned)
        raise PluginConfigError(
            f"the config sets {keys}, read only by the bundled "
            f"plugin(s) {', '.join(names)}, which it does not turn on: add "
            f"[plugins] bundled = {json.dumps(names)} (or list them in "
            f"[checks] disabled to keep them off)")


def load(cfg):
    """Load every plugin in `[plugins] load`, in order. A relative entry
    resolves against the config's root; an absolute one is used as given.
    `[plugins] bundled` is validated and `[plugins] paths` put on sys.path
    first. Each plugin's own directory goes on sys.path before it loads,
    so a multi-file plugin can import its sibling modules. Raises
    PluginConfigError for a value that is not a list of strings or an
    entry that is not a file; an exception the plugin raises while being
    imported propagates unchanged."""
    check_bundled(cfg)
    add_paths(cfg)
    listed = cfg.section('plugins').get('load', [])
    if not (isinstance(listed, list)
            and all(isinstance(rel, str) for rel in listed)):
        raise PluginConfigError(
            f"[plugins] load must be a list of strings, got {listed!r}")
    for rel in listed:
        path = (cfg.root / rel).resolve()
        if not path.is_file():
            raise PluginConfigError(
                f"[plugins] load: {rel!r} is not a file under {cfg.root}")
        sys.path.insert(0, str(path.parent))
        name = 'factcheck_plugin_' + path.stem.replace('-', '_')
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
