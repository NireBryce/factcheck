# Findings and exit statuses

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

Each finding prints as one line: `TAG  path: message`. Files are named
relative to the repository root, in the path and in the message, so the
same finding prints the same line in every checkout. A finding from a
heuristic that cannot be sure is tagged `REVIEW` and never fails a run
by itself; the output says when REVIEW findings were present, so they
are not missed. Every other finding is a hard finding and makes the run
exit with status 1.

## Exit status 2

Exit status 2 means factcheck could not run. The causes include:

- a usage error: an unknown flag or command, a flag missing its value,
  an unexpected extra argument, a fixer or pin tool given arguments it
  cannot use, or a root that is not a directory;
- a config file that cannot be used: a `--config` path that names no
  file, text that is not valid TOML, a `[plugins] load` entry that is
  not a file, a `[plugins] paths` entry that is not a directory, or a
  name in `[checks] disabled` that matches no check;
- a check run by name while `--skip` or `[checks] disabled` switches it
  off;
- `rules`, `summaries`, `no-faces` or `history`, which read git-tracked
  files, being run outside a git checkout (`paths`, `symbol-refs`,
  `drift`, `lessons-index` and `skill-files`' date check report a
  REVIEW finding there instead);
- a file a check reads as text that is not UTF-8 (`blocks`, `caps`,
  `review-age`, `drift` and `lessons-index` read some files with
  undecodable bytes replaced, and `no-faces` skips such files);
- a plugin check returning something other than `Finding` objects.

The message names a file that is not UTF-8 when the check read it
through `factcheck.textfile.read_text` (see [Plugin API](plugin-api.md)). The
message says which of these happened and names the check; it never
prints a traceback. After the findings, factcheck prints one
`-> TAG: see <advice>` line for each piece of fix advice the findings
carry, listing the tags it applies to. A finding that carries no advice
adds no such line.

## Checks left out of a run

`--skip=a,b` leaves the named checks out of `check` and says so in the
output. Write it with `=`: `--skip a,b` is an unknown flag. A `--skip`
name that matches no check is an error, so a misspelled name is
reported instead of being ignored. A check that needs the `nix` or
`gh` program runs only when that program is on `PATH`; without it, the
check is skipped and the output says so. A plugin check declares this
with `needs=("nix",)`; a name other than `nix` or `gh` is never
available.
