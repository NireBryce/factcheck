"""The fleet's generated regions: the host table, the categories index
tables, the module-counts table, and the module-tree diagram.

These are the tables nixos-configs' docs contain, so of the examples this
plugin depends most on one repo: it uses the tree plugin and the docs' page
layout. The facts in the tables come from the configured files at run time.
It shows how to move regions from another tool to factcheck: with this file
and its config in place, the regions come out byte-identical to that
tool's, and `tool_name` keeps the marker note the same.

The module-layout diagram needs `nix run` on the flake. The region declares
that in `needs`, so a machine without nix gets one REVIEW finding for it
and still checks everything else.

Config (`[regions]`, all with these defaults):

    [regions]
    flake = "flake"                # the flake the module-graph app runs from
    class-order = ["nixos", "homeManager", "darwin"]
    homelab = "homelab-config/homelab"
    nested-named-max = 3
    pages-dir = "wiki/config-structure/categories"
    tailnet-template = "ts-{short}"
    wipes-import = "impermanence"  # hosts importing this wipe /root
    wipes-darwin-label = "n/a"

    [[regions.module-counts]]
    label = "total `.nix` files under `flake/modules/`"
    # with no grep, the row counts files

    [[regions.module-counts]]
    label = "`with pkgs;` package lists"
    grep = "with pkgs;"
"""
import re

from factcheck import genregions
from factcheck.genregions import Block, GenError, Region

import tree

CLASS_ORDER = ['nixos', 'homeManager', 'darwin']


def _settings(root):
    # The regions read the `[tree]` section as well as their own.
    merged = {**tree._settings(root), **tree.cfg(root, 'regions')}
    return {
        'flake': merged.get('flake', 'flake'),
        'class_order': merged.get('class-order', CLASS_ORDER),
        'homelab': merged.get('homelab', 'homelab-config/homelab'),
        'nested_max': int(merged.get('nested-named-max', 3)),
        'pages': merged.get('pages-dir', 'wiki/config-structure/categories'),
        'tailnet': merged.get('tailnet-template', 'ts-{short}'),
        'wipes_import': merged.get('wipes-import', 'impermanence'),
        'wipes_darwin': merged.get('wipes-darwin-label', 'n/a'),
        'counts': merged.get('module-counts', DEFAULT_COUNT_ROWS),
        'prefix': merged.get('name-prefix', 'nire-'),
        'modules': merged.get('modules', 'flake/modules'),
        'host_dir': merged.get('host-config-dir', 'flake/modules/host-config'),
    }


DEFAULT_COUNT_ROWS = [
    {'label': 'total `.nix` files under `flake/modules/`'},
    {'label': 'header comment (`# This is a dirs-as-categories module…`)',
     'grep': '# This is a dirs-as-categories module file, which means'},
    {'label': '`# summary:` / `# package summary:` comment',
     'regex': r'(?m)^\s*# (?:package )?summary:'},
    {'label': '`with pkgs;` package lists', 'grep': 'with pkgs;'},
]

WIKI_GEN = '`just wiki-gen`'


def host_rows(root):
    """The roster in file order. 'Wipes /root?' says whether the host
    imports the configured module, directly or through a category. A darwin
    host shows n/a, because this convention changes the initrd stage, which
    darwin does not have. A NixOS host that does not wipe is bold, because
    the docs warn about it."""
    cfg = tree.cfg(root)
    st = _settings(root)
    categories = tree.find_categories(root)
    hosts = tree.actual_hosts(root)
    if not hosts:
        raise GenError('hosts file declares no hosts (or moved)')
    shorts = [host.removeprefix(st['prefix']) if st['prefix'] else host
              for host in hosts]
    for short_name in shorts:
        host_file = (root / st['host_dir'] / f'{short_name}-configuration.nix')
        if not host_file.exists():
            raise GenError(
                f'no {host_file.relative_to(root)} for a roster host')
    imports = tree.host_imports(root, categories, shorts)
    for name, cls in hosts.items():
        short = name.removeprefix(st['prefix']) if st['prefix'] else name
        if cls == 'darwin':
            wipes = st['wipes_darwin']
        elif st['wipes_import'] in imports[short]:
            wipes = 'yes'
        else:
            wipes = '**no**'
        yield name, {'Host': f'`{name}`', 'Class': cls,
                     'Wipes `/root`?': wipes,
                     'Tailnet name': '`' + st['tailnet'].format(short=short)
                                     + '`'}


def category_rows(homelab):
    """Index rows for every category with a docs page: the homelab
    umbrella and its nested categories when `homelab`, everything else
    otherwise. Ordered by area then name."""
    def rows(root):
        st = _settings(root)
        modules = root / st['modules']
        pages = root / st['pages']
        found = []
        for name, directory in tree.find_categories(root).items():
            rel = directory.relative_to(modules).as_posix()
            if (rel == st['homelab']
                    or rel.startswith(st['homelab'] + '/')) != homelab:
                continue
            if (pages / f'{name}.md').exists():
                link = f'{name}.md'
            elif (pages / name / '00-INDEX.md').exists():
                link = f'{name}/00-INDEX.md'
            else:
                continue  # no page, no row
            nested = sorted(
                category.name
                for category in tree.categories_under(root, directory))
            dir_cell = f'`{rel}/`'
            if 0 < len(nested) <= st['nested_max']:
                dir_cell += ' (+ nested ' + ', '.join(
                    f'`{nested_name}`' for nested_name in nested) + ')'
            elif nested:
                dir_cell += f' (+ {len(nested)} nested)'
            classes = tree.category_classes(directory)
            ordered = ([class_name for class_name in st['class_order']
                        if class_name in classes]
                       + sorted(classes - set(st['class_order'])))
            found.append(((rel.split('/')[0], name), name, {
                'Category': f'[{name}]({link})', 'Directory': dir_cell,
                'Class(es)': ', '.join(ordered)}))
        for _, name, cells in sorted(found, key=lambda row: row[0]):
            yield name, cells
    return rows


def count_rows(root):
    """One row per configured count. A row's pattern is the one a reader
    would grep for to check the count by hand; a row with no pattern counts
    files."""
    st = _settings(root)
    files = sorted((root / st['modules']).rglob('*.nix'))
    if not files:
        raise GenError(f'no .nix files under {st["modules"]}/')
    texts = [path.read_text() for path in files]
    for row in st['counts']:
        label, grep, regex = row.get('label'), row.get('grep'), row.get('regex')
        if grep is None and regex is None:
            count = len(files)
        elif regex:
            count = sum(1 for text in texts if re.search(regex, text))
        else:
            count = sum(1 for text in texts if grep in text)
        yield label, {'What': label, 'Files': str(count)}


def module_layout(root):
    """A Mermaid diagram of the areas and their direct categories, drawn by
    the module-graph app of the configured flake from the static reading of
    `root`. It does not evaluate `root`, which may be a test's fixture tree
    with no flake."""
    import json
    import subprocess
    st = _settings(root)
    modules = root / st['modules']
    if not modules.is_dir():
        raise GenError(f'no {st["modules"]}/ directory')
    doc = tree.static_document(root)
    if not doc['categories']:
        raise GenError(f'no categories under {st["modules"]}/')
    flake = (root / st['flake']).resolve()
    try:
        result = subprocess.run(
            ['nix', 'run', f'{flake}#module-graph', '--',
             'tree', '-', '--depth', '1', '--categories-only'],
            input=json.dumps(doc), capture_output=True, text=True)
    except FileNotFoundError:
        raise GenError('nix is not installed; the diagram needs the '
                       'module-graph app')
    if result.returncode:
        lines = result.stderr.strip().splitlines()
        raise GenError(
            f'module-graph failed: '
            f'{lines[-1] if lines else result.returncode}')
    return '```mermaid\n' + result.stdout.rstrip('\n') + '\n```'


def register():
    """Registers the regions. Called at import. The `source` strings are
    copied from the tool that wrote the regions before, because they appear
    in the marker line, and a different string would change every
    region."""
    tree.cfg  # noqa: B018  (fails at import, not during a check)
    genregions.register(Region(
        'hosts-table', 'wiki/fleet/hosts.md',
        "flake/modules/host-config/hosts.nix and each host's import list",
        ['Host', 'Class', 'Role', 'Wipes `/root`?', 'Tailnet name'],
        'Host', ['Role'], host_rows, tool_name=WIKI_GEN))
    for name, homelab, source in (
            ('categories-index-system', False,
             'the categories under flake/modules/ and the pages in '
             'wiki/config-structure/categories/'),
            ('categories-index-homelab', True,
             'the categories under flake/modules/homelab-config/homelab/ '
             'and the pages in wiki/config-structure/categories/')):
        genregions.register(Region(
            name, 'wiki/config-structure/categories/00-INDEX.md', source,
            ['Category', 'Directory', 'Class(es)', 'Imported by'],
            'Category', ['Imported by'], category_rows(homelab),
            tool_name=WIKI_GEN))
    genregions.register(Region(
        'module-counts',
        'wiki/config-structure/module-style-guide-for-agents.md',
        'a count of the .nix files under flake/modules/',
        ['What', 'Files'], 'What', [], count_rows, tool_name=WIKI_GEN))
    genregions.register(Block(
        'module-layout', 'wiki/config-structure/architecture.md',
        'the categories under flake/modules/, drawn by the '
        'flake-module-graph input',
        module_layout, needs=('nix',), tool_name=WIKI_GEN))


register()
