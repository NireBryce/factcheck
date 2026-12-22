"""anchors: every `#fragment` on a markdown link names a heading on the
target page, using the anchor GitHub generates for that heading. The
`links` check tests only that the target file exists, so it passes a link
whose file exists and whose fragment does not; this check reports that
link."""
import urllib.parse

from ..findings import Finding, at_line
from ..markers import is_markdown
from ..mdcore.links import destination, link_targets
from ..mdcore.slugs import github_slug
from ..registry import check
from ..textfile import read_text

SEE = "a rename left a reference behind: fix the link or restore the target"


def _page_anchors(path):
    """The set of heading anchors GitHub generates for the page at
    `path`."""
    from ..mdcore.headings import iter_headings
    seen = {}
    return {github_slug(text, seen)
            for _, text in iter_headings(read_text(path))}


@check('anchors', order=90,
       reads={})
def check_anchors(root, cfg):
    """Checks fragments within a page (`(#see-also)`) and into another
    page. Skips a link whose target file does not exist, which `links`
    reports, and a target that is not a markdown file, which has no
    headings to match."""
    cache = {}
    findings = []
    for path in cfg.scope('docs'):
        text = read_text(path)
        for link in link_targets(text):
            target = destination(link.group(1))
            if target.startswith(('http://', 'https://', 'mailto:')):
                continue
            if '#' not in target:
                continue
            file_part, _, frag = target.partition('#')
            file_part = urllib.parse.unquote(file_part)
            frag = urllib.parse.unquote(frag)
            if not frag:
                continue  # a bare (#) names no anchor
            resolved = (path.parent / file_part) if file_part else path
            if not resolved.exists():
                continue  # the `links` check reports this
            if not resolved.is_file() or not is_markdown(resolved):
                # Only a markdown page has heading anchors. A fragment on
                # a code file (`app.py#L12`) is a line anchor GitHub's
                # file view makes, and a directory has no page to read.
                continue
            if resolved not in cache:
                cache[resolved] = _page_anchors(resolved)
            if frag not in cache[resolved]:
                findings.append(Finding(
                    'BROKEN ANCHOR', at_line(path, text, link.start()),
                    f"({target}) -> {resolved} has no heading matching "
                    f"#{frag}", see=SEE))
    return findings
