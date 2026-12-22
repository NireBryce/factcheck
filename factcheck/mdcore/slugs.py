"""The anchor GitHub generates for a heading."""


def github_slug(raw, seen):
    """The slug GitHub gives heading `raw`, worked out from pages GitHub
    rendered. The text is lowercased, every character that isn't a letter,
    digit, space, hyphen or underscore is removed, and then each space
    becomes a hyphen. Nothing replaces a removed character. So one between
    two spaces leaves a double hyphen, and one between two letters joins
    them: `` `VMs/_lib/libvirt-vm.nix` `` becomes `vms_liblibvirt-vmnix`,
    confirmed on a rendered page.

    `seen` is a dict this function updates, so that a repeated heading gets
    the `-1` or `-2` suffix GitHub gives it. Pass a new `{}` for each page,
    and call the function for every heading on the page in document order,
    even one whose slug you don't need. Skipping a heading makes the later
    suffixes wrong.

    Known gap: the function reads the heading's markdown source, not its
    rendered text, so a heading that contains a `[text](url)` link gets a
    wrong slug with the URL's letters in it. Backticks, `**bold**` and
    `*italic*` give the right slug, because their marker characters are
    among those removed."""
    slug = raw.lower()
    slug = ''.join(char for char in slug if char.isalnum() or char in ' -_')
    slug = slug.replace(' ', '-')
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f'{slug}-{count}'
