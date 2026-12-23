"""Example factcheck plugin: counts the hosts in nixos-configs' hosts.nix,
where each host is one `<name> = mkHost {...}` or `mkDarwinHost {...}`
line. It reads the file as text, so it needs no nix.

Registers the `total`, `nixos` and `darwin` counters the counts check
consumes. Config:

    [roster]
    file = "flake/modules/host-config/hosts.nix"   # default shown
    name-prefix = "nire-"                          # default shown

Load it from the config:

    [plugins]
    load = [".../examples/nixos-plugins/roster.py"]
"""
import re

from factcheck.checks.counts import register_counter

HOST_LINE = re.compile(r'^\s*((?:nire-)?[\w-]+)\s*=\s*(mkHost|mkDarwinHost)\b',
                       re.M)


def hosts(root, cfg):
    settings = cfg.section('roster')
    path = root / settings.get('file', 'flake/modules/host-config/hosts.nix')
    prefix = settings.get('name-prefix', 'nire-')
    text = re.sub(r'#[^\n]*', '', path.read_text())
    out = {}
    for name, ctor in HOST_LINE.findall(text):
        if prefix and not name.startswith(prefix):
            continue  # guests and non-host entries, excluded by convention
        out[name] = 'darwin' if ctor.endswith('DarwinHost') else 'nixos'
    return out


@register_counter('total')
def total(root, cfg):
    return len(hosts(root, cfg))


@register_counter('nixos')
def nixos(root, cfg):
    return sum(1 for host_class in hosts(root, cfg).values()
               if host_class == 'nixos')


@register_counter('darwin')
def darwin(root, cfg):
    return sum(1 for host_class in hosts(root, cfg).values()
               if host_class == 'darwin')
