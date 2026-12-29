"""The built-in checks. Each submodule registers itself on import via
`@check`; importing this package registers all of them, and the bundled
plugins (`factcheck.bundled`) with them. A bundled check is registered
but runs only where `[plugins] bundled` turns it on."""
from . import (  # noqa: F401
    anchors, caps, commands, config_keys, conflicts, counts, docrefs,
    drift, fixrefs, generated, issue_refs, links, mirrors, paths, pins,
    portals, recipes, restatement, review_age, rules, skillfiles, skills,
    summaries, symbol_refs)
from .. import bundled  # noqa: F401
