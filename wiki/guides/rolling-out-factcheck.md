# Rolling out factcheck

_Last modified: 2026-12-22_

<!-- block:llm-notice -- from .agents/blocks/llm-notice.md; edit it there -->

_An LLM (Claude, through Claude Code) wrote this page. The maintainer checks it, but mistakes can slip through._

<!-- /block:llm-notice -->

This page gives an order for turning factcheck on in a repository whose
docs already exist, so that each step leaves the repository passing and
each decision is recorded where the next maintainer will see it. The
commands and config keys are in the book's
[Setting up factcheck](../../book/src/setting-up.md) and
[The checks](../../book/src/checks.md); its [walk-through](../../book/src/walkthrough.md) shows them on a
small repository first.

## Contents

- [Pin a revision](#pin-a-revision)
- [Run it once with no config](#run-it-once-with-no-config)
- [Write the scopes](#write-the-scopes)
- [Turn on more checks one at a time](#turn-on-more-checks-one-at-a-time)
- [Record what you turned off](#record-what-you-turned-off)
- [Gate commits and CI](#gate-commits-and-ci)
- [Moving the pin](#moving-the-pin)

## Pin a revision

Install factcheck at a named commit (this page calls that commit the
pin), so a change merged to factcheck reaches your repository only when
you move the pin. With nix, a flake
input records the commit in `flake.lock`; without nix, put the commit in
the install URL. The book's
[Setting up factcheck](../../book/src/setting-up.md#pin-a-revision-and-run-it-automatically)
shows both.

## Run it once with no config

Run `factcheck check` at the repository root before writing any config.
With no config it reads every markdown file and runs every core check.
Checks that need settings, such as `counts` or `paths`, report nothing
yet; checks that need none, such as `links`, `anchors` and `conflicts`,
report everything they find. Their findings are the cheapest to act on: a link to a missing file is wrong
whatever your conventions are.

Read each finding before you fix it. A finding that is wrong about your
docs is a bug in factcheck; report it in factcheck's
[issue tracker](https://github.com/NireBryce/factcheck/issues) rather
than rewording a correct
sentence until the check stops matching it. Fix the rest in one commit,
so that later commits show only what each new check found.

## Write the scopes

Create the config file `.agents/factcheck` (a TOML file with no
extension) and set the two scopes most checks read:

- `docs`: the files whose claims should hold today. Leave out files that
  record the past, such as a changelog or release notes, because they
  name files and commands that no longer exist on purpose.
- `pages`: the files that follow one page layout, if any do. The
  bundled plugins `contents`, `dates` and `siblings` read this scope, and so do the core `generated`,
  `docrefs`, `review-age` and `caps` checks.

Exclude generated and vendored markdown with `[scopes] exclude`. The
book's
[Setting up factcheck](../../book/src/setting-up.md#scopes-and-the-config-file)
shows the syntax.

## Turn on more checks one at a time

Turn on each further check in its own commit, and run `factcheck check`
after each. A commit that turns on a check and fixes its findings shows
a reviewer what the check found; several checks in one commit hide which
finding came from which check.

A reasonable order, from the fewest false findings to the most:

1. Checks that read a source of truth you already have. These already
   run, but need config if your files are not where they look by
   default: `recipes` reads the root `justfile`, and `skills` and
   `skill-files` read `.agents/skills` unless `[skills] dirs` names
   other directories.
2. `paths` (`[paths] enable = true`). Its findings are REVIEW only, so
   it never fails a run. Mark a name that is meant not to resolve with
   `<!-- path-ok: reason -->`.
3. Bundled plugins, only for the conventions your docs already follow.
   `dates` requires a date line under every title, `contents` a
   Contents list, `siblings` a condensed copy of each long page. A
   bundled plugin for a convention you don't keep reports every page.
4. Checks that need you to describe the repository, such as `counts`,
   `commands`, `pins` (named regions of a document, unrelated to the
   revision pin above) and `mirrors`. Each needs config before it reports
   anything; the book's checks table lists the keys.

After turning a check on, confirm it can report something on your docs:
introduce one error the check should catch in a real page, such as a
link to a missing file or a wrong count, and run the check by name. A check whose config
points at the wrong files reports nothing, and that run looks the same
as a clean one.

## Record what you turned off

When a check does not fit your repository, add it to `[checks]
disabled` with a comment that says why:

```toml
[checks]
# Our docs are published by a renderer whose heading anchors
# differ from GitHub's.
disabled = ["anchors"]
```

The comment is the record of the decision. A name in `disabled` that
matches no check stops the run, so a renamed check cannot drop out of
the list unnoticed.

## Gate commits and CI

Once `factcheck check` passes, run it from a pre-commit hook and in CI.
CI needs the full git history (`fetch-depth: 0`), because some checks
read when files last changed. The book's
[Setting up factcheck](../../book/src/setting-up.md#pin-a-revision-and-run-it-automatically)
shows both setups.

## Moving the pin

A newer factcheck can find more, and it can also find less: a check
whose matching changed may stop reporting a shape your docs use. Before
moving the pin, save the findings, move it, and compare:

```sh
factcheck check > /tmp/before.txt
# move the pin and reinstall
factcheck check > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

Read every line the diff removes as well as every line it adds. A
removed finding should match a fix in your docs, or a commit in
factcheck between the old pin and the new one that says the check
changed. Any other removed finding is a check that stopped seeing
something.

See also: [writing a plugin](writing-a-plugin.md) ·
[guides index](00-INDEX.md)
