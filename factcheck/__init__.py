"""factcheck: checks the claims a project's documentation makes against the
repository it documents.

When a rename, a deleted file or a changed config makes a doc wrong, git
and the markdown renderer give no error. factcheck reports many of these
mistakes: it extracts structured, checkable facts from markdown (link
targets, recipe mentions, page conventions, set-claims like "enrolls host
X") and compares them against reality (the filesystem, a justfile,
plugin-provided sources).

Layout:

- `registry`   the `@check` registry, which is also the subcommand table
- `findings`   the Finding model: tags, soft REVIEW findings, see-advice
- `report`     the two layouts a run's findings print in
- `config`     the config file (.agents/factcheck): file scopes, per-check bindings, plugins
- `mdcore`     markdown mechanics: fences, headings, GitHub slugs
- `checks`     the built-in checks
- `bundled`    bundled plugins: shipped checks a config turns on by name
- `plugins`    loading out-of-tree check modules, which register via `@check`
- `fixers`     the `@fixer` registry: commands that rewrite files
- `pintool`    the `pin-gen` and `pin-show` commands
- `textfile`   `read_text`, the UTF-8 reader checks and plugins use
- `testing`    helpers for testing a check, shared with plugin tests
- `gitfiles`   the list of git-tracked files
- `globs`      the one glob-to-regex translation scopes and checks use
- `capabilities`  external tools a check can declare with `needs`
- `pins`, `markers`, `genregions`  regions of a file named by structure,
               marker-delimited blocks, and generated tables

The public plugin API is `findings`, `registry`, `fixers`, `mdcore`,
`textfile` and `testing`; a changed signature there breaks consumers.

factcheck needs only the standard library (Python 3.11+) and runs from a
checkout with no install step, so it can run in git hooks and CI without a
package manager.
"""
__version__ = '0.3.0'
