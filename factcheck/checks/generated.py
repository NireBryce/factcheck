"""generated: every registered region is on its page and holds what its
source produces today. Plugins define the regions, because the facts they
render belong to the consuming repo. This check only reports;
`factcheck fix-generated <page>` rewrites stale regions, and a leading
`dry-run` word prints the rewrite without writing."""
from pathlib import Path

from .. import genregions, plugins
from ..fixers import fixer
from ..registry import check

USAGE = "usage: factcheck fix-generated [dry-run] <file.md> [file.md ...]\n"


@check('generated', order=130,
       reads={})
def check_generated(root, cfg):
    findings, _notes = genregions.run(root, cfg.scope('pages'), write=False)
    return findings


@fixer('fix-generated', usage=USAGE)
def fix_generated(root, cfg, files):
    """Rewrites every registered region on the named pages from its source,
    keeping hand-written cells per row; the `generated` check only reports.
    A leading `dry-run` word prints the same notes, with each stale
    region's new text, and writes nothing. Plugins are loaded first, since
    they are where regions come from. Prints what it updated, any hand
    text a dropped row carried, and the findings still standing after the
    write (an empty hand cell to fill in); exits 1 while any remain."""
    files = list(files)
    dry_run = files[0] == 'dry-run'
    if not dry_run and 'dry-run' in files:
        # A misplaced word must not turn a preview into a write.
        print(USAGE, end='')
        return 2
    if dry_run:
        files = files[1:]
        if not files:
            print(USAGE, end='')
            return 2
    try:
        plugins.load(cfg)
    except plugins.PluginConfigError as error:
        print(f"fix-generated: {error}")
        return 2
    pages = [(Path(name) if Path(name).is_absolute()
              else Path.cwd() / name).resolve()
             for name in files]
    root = Path(root).resolve()
    for page in pages:
        if not page.is_file():
            print(f"fix-generated: {page} does not exist")
            return 2
        if not page.is_relative_to(root):
            print(f"fix-generated: {page} is outside the repo root {root} "
                  f"(file arguments resolve against the current directory)")
            return 2
    findings, notes = genregions.run(root, pages, write=True,
                                     dry_run=dry_run)
    named = {named_page.relative_to(root).as_posix() for named_page in pages}
    # Drop MISSING REGION for a region whose page the user did not name:
    # this run never read that page.
    findings = [finding for finding in findings
                if not (finding.tag == 'MISSING REGION'
                        and finding.path not in named)]
    for line in notes:
        print(line)
    for finding in findings:
        print(finding)
    return 1 if findings else 0
