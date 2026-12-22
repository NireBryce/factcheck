"""links: every relative markdown link in the docs scope resolves to a real
file. It fits any repository: a link target either is a real path or is
not, so no judgement about historical prose is needed. The `anchors` check
tests the `#fragment` part of a link; this check tests only the file
part."""
import urllib.parse

from ..findings import Finding
from ..mdcore.links import destination, link_targets
from ..registry import check
from ..textfile import read_text

SEE = "a rename left a reference behind: fix the link or restore the target"


@check('links', order=80,
       reads={})
def check_links(root, cfg):
    """Skips `http(s)://`/`mailto:` targets (nothing on disk to check) and a
    pure in-page anchor (`(#see-also)`, no file component). A link title
    (`[t](page.md "Title")`) is not part of the path. Percent-decodes
    the target first -- a link to a directory whose name contains a space is
    written percent-encoded, and comparing the raw encoded string against
    the filesystem would make this check report a link that works."""
    findings = []
    for path in cfg.scope('docs'):
        for link in link_targets(read_text(path)):
            target = destination(link.group(1))
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            file_part = urllib.parse.unquote(target.split('#', 1)[0])
            if not file_part:
                continue  # pure in-page anchor, e.g. (#see-also)
            resolved = path.parent / file_part
            if not resolved.exists():
                findings.append(Finding(
                    'BROKEN LINK', str(path),
                    f"({target}) -> {resolved} does not exist", see=SEE))
    return findings
