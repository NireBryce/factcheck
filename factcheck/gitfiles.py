"""Git-tracked file listing.

Checks that must tell "on disk" from "in the repository" go through
here: an untracked file is missing from every clone, so a glob or link
that matches only untracked files is broken everywhere else. Needs git;
a check calling it should say so in its docstring."""
import subprocess


class NotAGitCheckout(Exception):
    """`root` is not inside a git checkout, or git isn't installed. The
    runner reports it once per check that needed git, never as a
    traceback."""


def tracked_files(root):
    """Paths, relative to `root`, of every git-tracked file under `root`,
    in the order `git ls-files` prints them. Raises NotAGitCheckout when
    git is missing or `root` is not inside a git checkout."""
    try:
        result = subprocess.run(['git', '-C', str(root), 'ls-files', '-z'],
                           capture_output=True, text=True)
    except FileNotFoundError:
        raise NotAGitCheckout('git is not installed') from None
    if result.returncode != 0:
        raise NotAGitCheckout(f'{root} is not inside a git checkout')
    return [name for name in result.stdout.split('\0') if name]
