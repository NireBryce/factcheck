"""Capabilities a check can declare it needs.

A check with `needs=("nix",)` runs only where the capability exists.
Elsewhere the runner skips it and prints a line saying so, so on a machine
without the external tool the run neither fails nor hides that the check
did not run.
"""
import shutil

_CAPABILITIES = {
    'nix': lambda: shutil.which('nix') is not None,
    'gh': lambda: shutil.which('gh') is not None,
}


def available(name):
    """Whether capability `name` exists on this machine. The known names
    are the keys of _CAPABILITIES; any other name counts as unavailable,
    so a misspelled `needs` entry skips its check everywhere, with a skip
    line."""
    probe = _CAPABILITIES.get(name)
    return probe() if probe else False
