#!/usr/bin/env python3
"""Make the book's links into the repository work on the published site.

    scripts/book_pages_links.py <book-dir> [--base URL]

The chapters link into the repository with `](../../README.md)`, which
resolves when the source is read on GitHub or in a checkout, and 404s once
mdBook has built the chapters into a site. This rewrites those links, in
every .md file under <book-dir>, to absolute GitHub URLs under --base
(default: this repository's main branch). Run it on a copy of the book,
as .github/workflows/book.yml does, never on the checkout: the source
keeps relative links so factcheck's `links` and `anchors` checks can test
them.

Only `](../../...)` is rewritten: the chapters sit directly in book/src,
so two levels up is the repository root. Fixture test:
tests/test_book_pages_links.py. Adapted from nixos-configs'
.agents/scripts/book_pages_links.py.
"""
import re
import sys
from pathlib import Path

BASE = "https://github.com/NireBryce/factcheck/blob/main/"
LINK = re.compile(r"\]\(\.\./\.\./([^)\s]*)\)")


def rewrite(text, base=BASE):
    return LINK.sub(lambda match: f"]({base}{match.group(1)})", text)


def main(arguments):
    base = BASE
    if "--base" in arguments:
        base_index = arguments.index("--base")
        if base_index + 1 >= len(arguments):
            print(__doc__)
            return 2
        base = arguments[base_index + 1]
        arguments = arguments[:base_index] + arguments[base_index + 2:]
    if len(arguments) != 1:
        print(__doc__)
        return 2
    changed = 0
    for page in sorted(Path(arguments[0]).rglob("*.md")):
        old = page.read_text(encoding="utf-8")
        new = rewrite(old, base)
        if new != old:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"book_pages_links: rewrote links in {changed} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
