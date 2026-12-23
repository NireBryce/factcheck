"""links: every relative markdown link in the docs scope resolves to a real
file. A link target either exists or does not, so every finding is hard.
The `anchors` check tests the `#fragment` part of a link; this check tests
only the file part."""
import urllib.parse

from ..findings import Finding, at_line
from ..mdcore.links import destination, link_targets
from ..registry import check
from ..textfile import read_text

SEE = "a rename left a reference behind: fix the link or restore the target"


@check('links', order=80,
       reads={})
def check_links(root, cfg):
    """Skips `http(s)://` and `mailto:` targets, which are not files, and a
    link to an anchor on the same page (`(#see-also)`). A link title
    (`[t](page.md "Title")`) is not part of the path. The target is
    percent-decoded first, because a link to a path with a space in it is
    written with `%20`, and no file on disk has that name."""
    findings = []
    for path in cfg.scope('docs'):
        text = read_text(path)
        for link in link_targets(text):
            target = destination(link.group(1))
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            file_part = urllib.parse.unquote(target.split('#', 1)[0])
            if not file_part:
                continue  # an anchor on the same page, e.g. (#see-also)
            resolved = path.parent / file_part
            if not resolved.exists():
                findings.append(Finding(
                    'BROKEN LINK', at_line(path, text, link.start()),
                    f"({target}) -> {resolved} does not exist", see=SEE))
    return findings
