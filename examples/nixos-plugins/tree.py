"""Reads the modules, categories and hosts of a flake whose directories are
its categories, for checks and generated regions. It reads the files as
text and does not evaluate them, so it runs without nix and on a test's
fixture tree.

It is a plugin because it reads nixos-configs' own conventions: module
files as `{ nixos = ...; }` attribute sets with four-space top-level keys,
`includes.<class> = [...]` host import lists, `mkHost`/`mkDarwinHost`
roster lines. Another repo's plugin would read that repo's conventions.

Config (`[tree]`), with nixos-configs' values as defaults:

    [tree]
    modules = "flake/modules"
    areas = ["general-config", "hardware-config", "homelab-config",
             "users-config"]          # the areas the wiki indexes
    hosts-file = "flake/modules/host-config/hosts.nix"
    host-config-dir = "flake/modules/host-config"
    name-prefix = "nire-"              # stripped for short names; "" keeps full
    host-constructors = { nixos = "mkHost", darwin = "mkDarwinHost" }
"""
import pathlib
import re

CLASS_KEYS = ('nixos', 'homeManager', 'darwin')
COMMENT = re.compile(r'#[^\n]*')
# A key of a module file's top-level attribute set: nixos-configs indents
# those by exactly four spaces, with `nixos =`, `homeManager.foo =` or
# `includes.nixos =`.
TOP_KEY = re.compile(r'(?m)^ {4}(\w+)(?:\.(\w+))?[\w.]*\s*=')
FLAG = re.compile(r'\bfolderIsCategory\s*=\s*(true|false)\s*;')
# `includes.<class> = [ "a" "b" ];` -- how a host or the home aggregate
# names what it includes.
INCLUDES = re.compile(r'includes\.(\w+)\s*=\s*\[(.*?)\]', re.S)
ENABLES = re.compile(r'enables\.(\w+)\s*=\s*\[(.*?)\]', re.S)

_CATEGORIES = {}


def cfg(root, section='tree'):
    from factcheck.config import Config
    return Config(root).section(section)


def _settings(root):
    section = cfg(root)
    return {
        'modules': section.get('modules', 'flake/modules'),
        'areas': tuple(section.get('areas',
                                   ['general-config', 'hardware-config',
                                    'homelab-config',
                                    'users-config'])),
        'hosts_file': section.get('hosts-file',
                                  'flake/modules/host-config/hosts.nix'),
        'host_dir': section.get('host-config-dir',
                                'flake/modules/host-config'),
        'prefix': section.get('name-prefix', 'nire-'),
        'ctors': section.get('host-constructors',
                             {'nixos': 'mkHost', 'darwin': 'mkDarwinHost'}),
    }


def _visible(path, base):
    """True when no component of the path starts with `_`, because
    import-tree skips those that do."""
    return '/_' not in '/' + str(path)[len(str(base)) + 1:]


def module_classes(path, text=None):
    """The classes a module file declares: its top-level class keys and any
    class it has `includes` for. Returns an empty set for a file that is
    not a module file (defaults.nix, a flake-parts module)."""
    if path.name == 'defaults.nix':
        return set()
    classes = set()
    for key, sub in TOP_KEY.findall(
            COMMENT.sub('', path.read_text()) if text is None else text):
        if key in CLASS_KEYS:
            classes.add(key)
        elif key == 'includes' and sub in CLASS_KEYS:
            classes.add(sub)
    return classes


def all_categories(root):
    """category name -> directory, for every category under the modules
    dir: a folder below the top level with a subfolder holding a module
    file, or one whose files set folderIsCategory (`false` opts out).

    Cached, keyed on every file's path, mtime and size, so a fixture tree
    a test edits between calls is read afresh."""
    st = _settings(root)
    modules = root / st['modules']
    files = [path for path in modules.rglob('*.nix')
             if _visible(path, modules)]
    key = (str(pathlib.Path(root).resolve()),
           tuple((str(path), stat.st_mtime_ns, stat.st_size)
                 for path in files for stat in [path.stat()]))
    if key not in _CATEGORIES:
        _CATEGORIES.clear()
        _CATEGORIES[key] = _read_categories(modules, files)
    return dict(_CATEGORIES[key])


def _read_categories(modules, files):
    # Compare paths as strings relative to modules/, because pathlib's
    # ancestor checks are slow here.
    base = len(str(modules)) + 1
    texts = {path: COMMENT.sub('', path.read_text()) for path in files}
    rel = {path: str(path)[base:] for path in files}
    module_dirs = {rel[path].rpartition('/')[0]
                   for path in files if module_classes(path, texts[path])}
    flags_in, folders = {}, set()
    for path in files:
        folder = rel[path].rpartition('/')[0]
        flags_in.setdefault(folder, set()).update(FLAG.findall(texts[path]))
        while folder:
            folders.add(folder)
            folder = folder.rpartition('/')[0]
    cats = {}
    for folder in sorted(folders):
        if '/' not in folder:
            continue                                   # an area
        flags = flags_in.get(folder, set())
        if flags == {'true'} or (flags != {'false'}
                                 and any(module_dir.startswith(folder + '/')
                                         for module_dir in module_dirs)):
            cats[folder.rpartition('/')[2]] = modules / folder
    return cats


def find_categories(root):
    """category name -> directory, for the categories in the configured
    areas, which are the ones the docs index. The checks skip every other
    area, because the docs do not cover it."""
    st = _settings(root)
    modules = root / st['modules']
    return {name: directory for name, directory in all_categories(root).items()
            if directory.relative_to(modules).parts[0] in st['areas']}


def actual_hosts(root):
    """host name (with its prefix) -> class, read straight from the hosts
    file. Checks and generated regions both use it, so a host added to that
    file appears in both."""
    st = _settings(root)
    ctors = st['ctors']
    rx = re.compile(
        r'^\s*(' + re.escape(st['prefix']) + r'[\w-]+)\s*=\s*('
        + '|'.join(re.escape(ctor_name)
                   for ctor_name in ctors.values()) + r')\b', re.M)
    text = COMMENT.sub('', (root / st['hosts_file']).read_text())
    by_ctor = {ctor_name: host_class
               for host_class, ctor_name in ctors.items()}
    return {name: by_ctor[ctor]
            for name, ctor in rx.findall(text)}


def category_classes(category_dir):
    """The classes declared by any module file under this category's own
    directory tree. A nested category's files live physically under the
    umbrella's tree too, so their classes count as well, because the
    Class(es) column says what including this name brings in."""
    classes = set()
    for path in category_dir.rglob('*.nix'):
        if _visible(path, category_dir):
            classes |= module_classes(path)
    return classes


def categories_under(root, directory):
    """The categories nested anywhere under `directory`, a category's own
    directory."""
    prefix = str(directory) + '/'
    return [category for category in all_categories(root).values()
            if str(category).startswith(prefix)]


def nested_category_names(root, categories, name):
    """`name` plus every category nested (at any depth) under its own
    directory. Including a category includes everything beneath it, so
    for "does this host import category X" a host that includes the
    umbrella counts as importing X even though X never appears literally
    in the host's own `includes`."""
    if name not in categories:
        return {name}
    directory = categories[name]
    return {name} | {category.name
                     for category in categories_under(root, directory)}


def roster(root):
    """(short names in roster order, the nixos-class ones as a set). A
    short name is the prefixed name without its prefix, which is how the
    per-host files and the docs' Imported by columns write it."""
    st = _settings(root)
    hosts = actual_hosts(root)
    short = lambda name: name.removeprefix(st['prefix']) if st['prefix'] \
        else name
    return ([short(host) for host in hosts],
            {short(host) for host, cls in hosts.items() if cls == 'nixos'})


def host_imports(root, categories, hosts):
    """host short-name -> set of category names it effectively imports --
    the names in its own `includes`, expanded through any umbrella
    category among them."""
    st = _settings(root)
    out = {}
    for host in hosts:
        host_file = root / st['host_dir'] / f'{host}-configuration.nix'
        if not host_file.exists():
            print(f"WARN  expected host file missing: {host_file}")
            continue
        text = COMMENT.sub('', host_file.read_text())
        literal = set()
        for _, names in INCLUDES.findall(text):
            literal.update(re.findall(r'"([\w-]+)"', names))
        effective = set()
        for category in literal:
            effective |= nested_category_names(root, categories, category)
        out[host] = effective
    return out


def static_document(root):
    """The input the module-graph app reads (categories, and modules with
    their classes, includes and enables), built from the files' text
    without nix."""
    st = _settings(root)
    modules = root / st['modules']
    rel = lambda path: path.relative_to(modules).as_posix()
    doc = {'version': 1, 'classes': list(CLASS_KEYS), 'folders': [],
           'categories': {
               category: {'dir': rel(directory), 'members': [], 'nested': [],
                          'flag': None}
               for category, directory in all_categories(root).items()},
           'modules': {}, 'includes': {}, 'enables': {}}
    for path in sorted(modules.rglob('*.nix')):
        if not _visible(path, modules):
            continue
        classes = module_classes(path)
        if not classes:
            continue
        name = path.parent.name if path.name == 'default.nix' else path.stem
        doc['modules'][name] = {
            'path': rel(path),
            'classes': [class_name for class_name in CLASS_KEYS
                        if class_name in classes]}
        text = COMMENT.sub('', path.read_text())
        for kind, pattern in (('includes', INCLUDES), ('enables', ENABLES)):
            for cls, names in pattern.findall(text):
                doc[kind].setdefault(name, {})[cls] = \
                    re.findall(r'"([\w-]+)"', names)
    return doc
