# Findings and exit statuses

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

factcheck prints findings in one of three layouts. `--format` chooses one:

- `auto`, the default, is `grouped` when the output goes to a terminal and
  `lines` everywhere else, such as in a pipe, a CI log or an agent's shell.
- `lines` prints each finding as one line, `TAG  path: message`, in the
  order the checks ran. Use it for output that a script reads.
- `grouped` prints the findings of each file together, sorted by line, wraps
  long messages to the width of the terminal, and ends with a count.
- `json` prints one JSON object per finding, one object per line, with the
  fields `tag`, `path`, `message` and `review`, and `see` when the finding
  carries advice. Every other line of a run, the status line included, goes
  to stderr, so stdout holds nothing but the objects, and a run with no
  findings prints none. `tag` is `null` for a finding that has none. The
  layout applies to runs of checks, not to `checks`, the fixers or the pin
  tools. Use it for a program that reads findings.

[The walk-through](walkthrough.md#break-the-docs) shows a run in the
`lines` and `grouped` layouts.

The `grouped` layout ends a run that has findings with a count line. It
reads `Failed: 3 findings in 2 files` when hard findings were present,
`Failed: 1 finding in 1 file, and 1 more to review` when REVIEW findings
were present as well, and `Passed: 1 finding to review in 1 file` when there
were only REVIEW findings. Under `--fail-on-review`, that last case reads
`Failed: 1 finding to review in 1 file`.

When a check could not run because the root is not in a git checkout, a count
of REVIEW findings has no `Passed:` word, as in
`2 findings to review in 1 file`, and the run exits with status 2. A
`skipped` line before the findings names each such check, and the line after
the count says how many there were.

In a terminal, `grouped` prints hard findings in red and REVIEW findings in
yellow. To turn color off, set the environment variable `NO_COLOR` to any
value, such as `1`.

The path has the line number after it, as in `README.md:3`, when the check
knows the line. It may instead carry a line range, as in `README.md:4-6`,
for a finding that covers several lines: `grouped` sorts a file's findings
by the range's first line and prints a range as `lines 4-6`. No check that
factcheck ships emits a range today; the form exists for a plugin's
findings. Files are named relative to the repository root, in the path and in
the message, so the same finding prints the same line in every checkout.

A finding from a heuristic that cannot be sure is tagged `REVIEW` and
never fails a run by itself; the output says when REVIEW findings were
present, so they are not missed. Every other finding is a hard finding and
makes the run exit with status 1. A repository that wants REVIEW findings
to fail a run, such as a CI job that gates on them, passes the global
option `--fail-on-review`: a run that printed any REVIEW finding then
exits with status 1. When the REVIEW findings are the only reason, the run
says that the flag failed it. Exit status 2 still takes precedence, and a
run with no findings still exits 0.

## Exit status 2

Exit status 2 means factcheck could not run. The causes include:

- a usage error: an unknown flag or command, a flag missing its value,
  an unexpected extra argument, a fixer or pin tool given arguments it
  cannot use, or a root that is not a directory;
- a config file that cannot be used: a `--config` path that names no
  file, text that is not valid TOML, a section that is not a table, such
  as `portals = 3`, a setting with the wrong kind of value, such as
  `docs = "README.md"` where `[scopes]` needs a list, a `[plugins] load`
  entry that is
  not a file, a `[plugins] paths` entry that is not a directory, or a
  name in `[checks] disabled` that matches no check;
- a check run by name while `--skip` or `[checks] disabled` switches it
  off;
- `rules`, `summaries`, `no-faces` or `history`, which read git-tracked
  files, being run outside a git checkout (`paths`, `symbol-refs`,
  `drift`, `lessons-index` and `skill-files`' date check report a
  REVIEW finding there instead);
- a file a check reads as text that is not UTF-8 (`portals`, `caps`,
  `review-age`, `drift` and `lessons-index` read some files with
  undecodable bytes replaced, and `no-faces` skips such files);
- a fixer given a file that does not exist or cannot be read or written;
- a plugin check returning something other than `Finding` objects, or a
  `Finding` whose path or message is not text.

The message names a file that is not UTF-8 when the check read it
through `factcheck.textfile.read_text` (see [Plugin API](plugin-api.md)). The
message says which of these happened and names the check. Only an error
inside a plugin's own code ends in a traceback, which shows its author
where it happened.

After the findings, factcheck prints each piece of fix
advice the findings carry once, with the tags it applies to: under "How to
fix" in the `grouped` layout, and as a `-> TAG: see <advice>` line in the
`lines` layout. A finding that carries no advice
adds no such line. The `json` layout has no such lines: each finding's
`see` field carries its advice.

## Checks left out of a run

`--skip=a,b` leaves the named checks out of `check` and says so in the
output. Write it with `=`: `--skip a,b` is an unknown flag. A `--skip`
name that matches no check is an error, so a misspelled name is
reported instead of being ignored. A check that needs an
outside program runs only when that program is on `PATH`; without it, the
check is skipped and the output says so. Of the checks factcheck ships,
only `issue-refs` needs one, the GitHub command-line tool `gh`. A plugin
check declares what it needs with `needs=("gh",)`. The names it can use
are `gh` and `nix`; any other name is never available.
