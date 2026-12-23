"""skill-files: checks the skill files themselves, meaning every .md file
under each `[skills] dirs` entry.

These lookups, which other checks run over the docs, run on the skill files
too:

- `just <recipe>` mentions, read when backticked anywhere or bare inside
  fenced code. Bare prose is skipped, because a phrase such as "just say
  what you're doing" would otherwise be read as a recipe.
- skill mentions, which must name an existing skill directory.
- relative links, whose target file must exist.
- backticked paths that start with one of `rooted-prefixes`, which must
  exist at the repo root. A name with no such prefix is not checked.

Each SKILL.md is also checked for: a frontmatter `name` matching its
directory; a one-sentence `description` with no repo path; an optional
`when_to_use` whose length plus the description's stays under
`listing-cap`, the character limit of Claude Code's skill listing; values
that parse as plain YAML; a `**Needs:**` tag line, if present, placed
under the H1 with tags from `needs-tags`, and required when the body
matches `needs-cue`; and no dynamic
injection (a ```! block or an inline !`command`, which Claude Code runs
when the skill loads, without asking)."""
import re
import subprocess

from ..bundled import dates
from ..config import without_symlinks
from ..findings import Finding, at_line
from ..mdcore import fences
from ..registry import check
from .recipes import find_justfile, justfile_recipes, mention_recipe
from .skills import SKILL_MENTION, skill_dirs, unknown_skill_where
from ..textfile import read_text, split_lines

FRONTMATTER_NAME = re.compile(r'^name: (.+)$', re.M)
FRONTMATTER_DESC = re.compile(r'^description: (.+)$', re.M)
# A description or when_to_use may not carry a repo path. _desc_path
# matches what reads as one: a leading ./ or ../, or one of these prefixes
# followed by a slash and more path. A bare topic word such as "wiki" does
# not match. The prefix is not anchored, so it also matches inside an
# absolute path such as /mnt/wiki/data.
DESC_PATH_PREFIXES = ('wiki', 'flake', '.agents', '.github', 'scripts')


def _desc_path(prefixes):
    return re.compile(
        r'(?:\.{1,2}/|(?:' + '|'.join(re.escape(prefix) for prefix in prefixes)
        + r')/[\w./-]+)')
DESC_SENTENCE_END = re.compile(r'[.!?](?:\s|$)')
FRONTMATTER_WHEN = re.compile(r'^when_to_use:(.*)$', re.M)
FRONTMATTER_KEY = re.compile(r'^([^\s:#][^:]*):', re.M)
# `!` then a backtick, at line start or after whitespace: inline injection.
INJECTION = re.compile(r'(?:^|\s)!`')
MARKDOWN_LINK = re.compile(r'\]\(([^)\s]+)\)')
# A plain (unquoted) YAML scalar can't start with an indicator character or
# contain ': ' or ' #'. The regexes above read such a line, but the
# harness's YAML parser rejects it or cuts it short.
YAML_PLAIN_BAD_START = tuple('"\'[]{}>|*&!%@`,?#-')
YAML_PLAIN_BAD_INNER = (': ', ' #')
NEEDS_LINE = re.compile(r'^\*\*Needs:\*\*[ \t]*(.*)$', re.M)
# A fenced `just` command, up to the end of the line or the first `|`,
# `;`, `&`, quote, backtick or `)`: the same text a backticked mention
# holds, so `_recipe_name` reads both. The quote and `)` end a command
# nested in another one, as in `ssh host 'cd dir && just build'` or
# `$(just name)`.
BARE_JUST = re.compile(r'\bjust ([A-Za-z_][^|;&\'"`)\n]*)')

# The SKILL.md frontmatter keys Claude Code documents, from the
# frontmatter table at https://code.claude.com/docs/en/skills (read
# 2026-12-15). It ignores any other key without an error.
DOCUMENTED_KEYS = [
    'name', 'description', 'when_to_use', 'argument-hint', 'arguments',
    'disable-model-invocation', 'user-invocable', 'allowed-tools',
    'disallowed-tools', 'model', 'effort', 'context', 'agent', 'background',
    'hooks', 'paths', 'shell', 'metadata', 'license', 'compatibility',
]

DEFAULTS = {
    'allowed-keys': DOCUMENTED_KEYS,
    'banned-keys': [],
    'desc-max-words': 30,       # REVIEW only
    'when-max-words': 40,       # REVIEW only
    'listing-cap': 1536,        # the harness's description+when_to_use cap
    'rooted-prefixes': list(DESC_PATH_PREFIXES),
    'needs-tags': ['bash-guards'],
    'needs-cue': (r'\bsops (?:-[deirs]\b|--(?:decrypt|encrypt|extract|'
                  r'rotate|in-place)\b|decrypt|updatekeys|edit)|'
                  r'/run/secrets|reset --hard|\bnix eval\b'),
    'needs-cue-tag': 'bash-guards',
    'last-modified': False,     # require the date line as the last line
    # REVIEW only. Claude Code recommends keeping SKILL.md under 500
    # lines, and after compaction keeps the first 5,000 tokens of each
    # invoked skill (same page, "Skill content lifecycle").
    'max-lines': 500,
    'max-tokens': 5000,
}
# The size warning estimates tokens as characters / 4.
CHARS_PER_TOKEN = 4


def _just_mentions_in_skill(text):
    """{mention: the first line it is on} for the `just <recipe>` mentions
    in a skill file: backticked anywhere, or bare inside a fenced code
    block. Bare text outside fences is not read, because it uses "just" as
    an ordinary word ("just say what you're doing")."""
    backticked = re.compile(r'`just ([^`]+)`')
    found = [(match.group(1), text.count('\n', 0, match.start()) + 1)
             for match in backticked.finditer(text)]
    for number, line, kind in fences.scan_lines(text):
        if kind == fences.BODY:
            found.extend((match.group(1), number)
                         for match in BARE_JUST.finditer(line))
    first_line = {}
    for mention, number in found:
        mention = mention.strip()
        first_line[mention] = min(number, first_line.get(mention, number))
    return first_line


def _recipe_name(mention):
    """The recipe a `just` mention runs, read the way the `recipes` check
    reads one (`recipes.mention_recipe`: overrides and just's own flags
    are stepped over), or None when there is none or it is a placeholder
    such as `<recipe>`."""
    name = mention_recipe(mention)
    if name is None or '<' in name:
        return None
    return name


# YAML problems in frontmatter that make the parse fail. Each rule below
# was observed on 2026-12-15 to be a parse error in both the npm `yaml`
# (2.9.1) and `js-yaml` (5.6.0) packages; a case where they disagree,
# such as a `!tag` value, is not reported here. When the parse fails,
# Claude Code loads the skill with every frontmatter field dropped.
YAML_KEY_LINE = re.compile(r'^([^\s#][^:]*):(?=\s|$)(.*)$')
YAML_BLOCK_HEADER = re.compile(r'[-+]?\d?[-+]?\s*(?:#.*)?')
YAML_BAD_PLAIN_START = tuple('@`%,*')


def _closing_quote(value):
    """The index of the quote that closes `value`'s opening quote, or
    None. A double-quoted scalar escapes with a backslash; a
    single-quoted one escapes a quote by doubling it."""
    quote = value[0]
    index = 1
    while index < len(value):
        char = value[index]
        if quote == '"' and char == '\\':
            index += 2
            continue
        if char == quote:
            if quote == "'" and value[index + 1:index + 2] == "'":
                index += 2
                continue
            return index
        index += 1
    return None


def _flow_depth(value):
    """How many `[` and `{` stay open at the end of `value`, ignoring
    brackets inside quotes."""
    depth = 0
    quote = None
    for char in value:
        if quote:
            if char == quote:
                quote = None
        elif char in '"\'':
            quote = char
        elif char in '[{':
            depth += 1
        elif char in ']}':
            depth -= 1
    return depth


def _yaml_value_problem(value, continues):
    """Why a top-level value fails to parse, or None. `continues` is true
    when indented lines follow, which may finish a quote, a flow collection
    or a block scalar."""
    if not value:
        return None
    first = value[0]
    if first in '"\'':
        end = _closing_quote(value)
        if end is None:
            return None if continues else "a quote that is never closed"
        rest = value[end + 1:].strip()
        if rest and not rest.startswith('#'):
            return "text after the closing quote"
        return None
    if first in '[{':
        if _flow_depth(value) > 0 and not continues:
            return f"a '{first}' that is never closed"
        return None
    if first in '|>':
        if not YAML_BLOCK_HEADER.fullmatch(value[1:]):
            return (f"text on the same line as the '{first}' block scalar "
                    f"indicator")
        return None
    if value.startswith(YAML_BAD_PLAIN_START):
        return f"an unquoted value that starts with '{first}'"
    plain = value.split(' #', 1)[0]
    if re.search(r':(?:\s|$)', plain):
        return "a ': ' inside an unquoted value; quote the value"
    return None


def _yaml_problems(head):
    """(line number in the file, key or None, problem) for each parse
    error the rules above find in the frontmatter `head`, the text
    between the two `---` lines."""
    problems = []
    lines = head.split('\n')
    keys = set()
    last_value_empty = False
    for index, line in enumerate(lines):
        number = index + 1
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        indent = line[:len(line) - len(line.lstrip(' \t'))]
        if '\t' in indent:
            problems.append((number, None, "a tab in the indentation"))
            continue
        if indent:
            continue
        if line == '-' or line.startswith('- '):
            if not last_value_empty:
                problems.append((number, None,
                                 "a '- ' item after a key that already has "
                                 "a value"))
            continue
        match = YAML_KEY_LINE.match(line)
        if not match:
            problems.append((number, None, "a line that is not 'key: value'"))
            last_value_empty = False
            continue
        key, value = match.group(1).strip(), match.group(2).strip()
        if key in keys:
            problems.append((number, key, f"a second '{key}' key"))
        keys.add(key)
        following = next((later for later in lines[index + 1:]
                          if later.strip()), '')
        continues = following[:1] in (' ', '\t')
        problem = _yaml_value_problem(value, continues)
        if problem:
            problems.append((number, key, problem))
        last_value_empty = not value
    return problems


def _last_commit_date(root, rel):
    """The committer date (YYYY-MM-DD) of the last commit that touched
    `rel`, '' when no commit has, or None outside a git checkout."""
    result = subprocess.run(
        ['git', '-C', str(root), '-c', 'core.quotepath=off', 'log', '-1',
         '--format=%cs', '--', rel], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _check_last_modified(root, rel, text, rx, git_state):
    """Findings about a SKILL.md's date line: the `[dates] line` must be
    the last non-blank line and hold a real date. A date older than the
    file's last commit is a REVIEW. `git_state` is a dict shared by every
    skill in a run, so that a run outside a git checkout reports that
    once."""
    lines = [(number, line) for number, line
             in enumerate(split_lines(text), 1) if line.strip()]
    last, last_line = lines[-1] if lines else (0, '')
    match = rx.match(last_line)
    if not match:
        elsewhere = [number for number, line in lines if rx.match(line)]
        if elsewhere:
            return [Finding(
                'MISPLACED LAST-MODIFIED', f"{rel}:{elsewhere[-1]}",
                "the date line must be the last non-blank line")]
        return [Finding(
            'MISSING LAST-MODIFIED', str(rel),
            f"no `{dates.DEFAULT_LINE.format(date='YYYY-MM-DD')}` line as "
            f"the last non-blank line")]
    date = dates.parse_date(match.group(1))
    if date is None:
        return [Finding(
            'INVALID DATE', f"{rel}:{last}",
            f"Last modified says {match.group(1)}, which is not a real date")]
    committed = _last_commit_date(root, rel.as_posix())
    if committed is None:
        if git_state.get('warned'):
            return []
        git_state['warned'] = True
        return [Finding(
            'LAST-MODIFIED NEEDS GIT', str(root),
            "not a git checkout: skill dates are not compared with commits",
            review=True)]
    if committed and date.isoformat() < committed:
        return [Finding(
            'STALE LAST-MODIFIED', f"{rel}:{last}",
            f"Last modified says {date}, but the file was last committed on "
            f"{committed}; update the date if the content changed",
            review=True)]
    return []


def _check_size(rel, text, max_lines, max_tokens):
    """REVIEW findings for a SKILL.md over the line or estimated-token
    size."""
    findings = []
    line_count = len(split_lines(text))
    if max_lines and line_count > max_lines:
        findings.append(Finding(
            'SKILL SIZE', str(rel),
            f"{line_count} lines, over {max_lines}; move reference material "
            f"into separate files", review=True))
    tokens = len(text) // CHARS_PER_TOKEN
    if max_tokens and tokens > max_tokens:
        findings.append(Finding(
            'SKILL SIZE', str(rel),
            f"about {tokens} tokens (characters / {CHARS_PER_TOKEN}), over "
            f"{max_tokens}; after compaction only the start of an invoked "
            f"skill is kept, so put what matters first", review=True))
    return findings


def _check_needs(rel, text, tags_allowed, cue_rx, cue_tag):
    """Findings about the `**Needs:**` tag line, which replaces a "this
    assumes X" sentence in each skill. It must sit between the H1 and the
    first `## ` heading and use only tags in `tags_allowed`. A body that
    matches `cue_rx` must have the tag `cue_tag`. A tag line inside a fence
    is an example and is not read."""
    findings = []
    body = text.split('---', 2)[2] if text.startswith('---') else text
    body_start = len(text) - len(body)
    lines_before = text.count('\n', 0, body_start)
    seen_h2 = False
    tags = set()
    for number, line, kind in fences.scan_lines(body):
        if kind != fences.TEXT:
            continue
        if line.startswith('## '):
            seen_h2 = True
        match = NEEDS_LINE.match(line)
        if not match:
            continue
        where = f"{rel}:{lines_before + number}"
        if seen_h2:
            findings.append(Finding(
                'NEEDS PLACEMENT', where,
                "the **Needs:** line belongs between the H1 and the first "
                "'## ' heading"))
            continue
        for tag in (raw.strip() for raw in match.group(1).split(',')):
            if tag not in tags_allowed:
                findings.append(Finding(
                    'UNKNOWN TAG', where,
                    f"**Needs:** '{tag}' -- not one of {sorted(tags_allowed)}; "
                    f"extend the vocabulary deliberately"))
            tags.add(tag)
    if cue_tag not in tags:
        cue = cue_rx.search(body) if cue_rx else None
        if cue:
            findings.append(Finding(
                'MISSING TAG', at_line(rel, text, body_start + cue.start()),
                f"mentions '{cue.group(0)}', which the guards tied to "
                f"'{cue_tag}' cover -- add `**Needs:** {cue_tag}` under "
                f"the H1"))
    return findings


def _check_injection(rel, text):
    findings = []
    for lineno, line, kind in fences.scan_lines(text):
        if kind == fences.OPENER:
            if line.lstrip().startswith("```!"):
                findings.append(Finding(
                    'INJECTION', f"{rel}:{lineno}",
                    "a ```! block runs at skill load, with no prompt -- "
                    "spell the command in ## Applies to instead"))
            continue
        if kind == fences.TEXT and INJECTION.search(line):
            findings.append(Finding(
                'INJECTION', f"{rel}:{lineno}",
                "an inline !`command` runs at skill load, with no prompt; "
                "in prose, don't put ! directly before a backtick"))
    return findings


def _check_frontmatter_extras(rel, head, desc_match, options, unparsed=()):
    """Findings about unknown and banned keys, values that YAML would not
    read as plain text, and the optional `when_to_use`, which the harness
    appends to the description in its skill listing. `desc_match` is
    FRONTMATTER_DESC's match in `head`. `unparsed` names the
    keys a YAML PARSE finding already covers, so their shape is not
    reported twice."""
    findings = []
    keys = set(options['allowed-keys'])
    banned = set(options['banned-keys'])
    cap = options['listing-cap']
    desc_path = _desc_path(options['rooted-prefixes'])
    for match in FRONTMATTER_KEY.finditer(head):
        key = match.group(1).strip()
        where = at_line(rel, head, match.start())
        if key in banned:
            findings.append(Finding(
                'BANNED KEY', where,
                f"frontmatter key '{key}' is in [skill-files] banned-keys"))
        elif key not in keys:
            findings.append(Finding(
                'UNKNOWN KEY', where,
                f"frontmatter key '{key}' -- not one of {sorted(keys)}; a "
                f"misspelt key is silently ignored, so extend the key set "
                f"deliberately"))
    for number, line in enumerate(split_lines(head), 1):
        if line[:1].isspace() and line.strip():
            findings.append(Finding(
                'FRONTMATTER SHAPE', f"{rel}:{number}",
                f"indented/continuation line '{line.strip()[:40]}' -- every "
                f"value stays on one line"))
    desc = desc_match.group(1).strip()
    values = [('description', desc, at_line(rel, head, desc_match.start()))]
    when_m = FRONTMATTER_WHEN.search(head)
    when = when_m.group(1).strip() if when_m else None
    if when is not None:
        when_where = at_line(rel, head, when_m.start())
        values.append(('when_to_use', when, when_where))
        if not when:
            findings.append(Finding(
                'WHEN_TO_USE SHAPE', when_where,
                "when_to_use is empty or a block scalar"))
        if desc_path.search(when):
            findings.append(Finding(
                'WHEN_TO_USE SHAPE', when_where,
                "when_to_use contains a repo path"))
        total = len(desc) + len(when)
        if total > cap:
            findings.append(Finding(
                'WHEN_TO_USE SHAPE', when_where,
                f"description + when_to_use is {total} chars, over the "
                f"{cap}-char listing cap -- the tail is truncated"))
        if len(when.split()) > options['when-max-words']:
            findings.append(Finding(
                'REVIEW', when_where,
                f"when_to_use is {len(when.split())} words (over "
                f"{options['when-max-words']}) -- trigger detail that belongs in "
                f"## Applies to", review=True))
    for key, value, where in values:
        if key in unparsed:
            continue
        if value and (value.startswith(YAML_PLAIN_BAD_START)
                      or any(inner in value
                             for inner in YAML_PLAIN_BAD_INNER)):
            findings.append(Finding(
                'FRONTMATTER SHAPE', where,
                f"{key} is not a plain YAML scalar (leading indicator "
                f"character, ': ', or ' #') -- the harness's YAML parse "
                f"fails or truncates it; reword"))
    return findings


def _check_relative_links(path, rel, text):
    """Findings for relative links to a file that does not exist. Unlike
    the `links` check, this does not percent-decode the target."""
    findings = []
    for match in MARKDOWN_LINK.finditer(text):
        target = match.group(1).split('#', 1)[0]
        if (not target or '<' in target or '*' in target
                or target.startswith(('http://', 'https://', 'mailto:'))):
            continue
        if not (path.parent / target).resolve().exists():
            findings.append(Finding(
                'MISSING LINK', at_line(rel, text, match.start()),
                f"({match.group(1)}) resolves to nothing"))
    return findings


def _check_recipes(rel, text, recipes, justfile_rel):
    """Findings for `just <recipe>` mentions of a recipe that isn't in
    `recipes`, the names in the justfile at `justfile_rel`."""
    findings = []
    for mention, number in _just_mentions_in_skill(text).items():
        name = _recipe_name(mention)
        if name is not None and name not in recipes:
            findings.append(Finding(
                'UNKNOWN RECIPE', f"{rel}:{number}",
                f"`just {mention}` -- '{name}' is not a recipe in "
                f"{justfile_rel}"))
    return findings


def _check_rooted_paths(root, rel, text, rooted_rx):
    findings = []
    for match in rooted_rx.finditer(text):
        candidate = match.group(1).rstrip('/')
        if '<' in candidate or '*' in candidate:
            continue
        if not (root / candidate).exists():
            findings.append(Finding(
                'MISSING PATH', at_line(rel, text, match.start()),
                f"`{candidate}` does not exist at the repo root"))
    return findings


def _check_skill_mentions(rel, text, real, skills_dirs):
    findings = []
    for match in SKILL_MENTION.finditer(text):
        name = match.group(1) or match.group(2)
        if name not in real:
            findings.append(Finding(
                'UNKNOWN SKILL', at_line(rel, text, match.start()),
                f"'{name}' {unknown_skill_where(name, skills_dirs)}"))
    return findings


def _check_description(where, desc, max_words, desc_path):
    """Findings about the form of the `description:` value at `where`, a
    `path:line`."""
    findings = []
    if desc_path.search(desc):
        findings.append(Finding(
            'DESCRIPTION SHAPE', where,
            "description contains a repo path"))
    if '(' in desc:
        findings.append(Finding(
            'DESCRIPTION SHAPE', where,
            "parenthetical in description"))
    if len(DESC_SENTENCE_END.findall(desc)) > 1:
        findings.append(Finding(
            'DESCRIPTION SHAPE', where,
            "description is more than one sentence"))
    if len(desc.split()) > max_words:
        findings.append(Finding(
            'REVIEW', where,
            f"description is {len(desc.split())} words (over "
            f"{max_words}) -- scope detail that belongs in "
            f"## Applies to", review=True))
    return findings


def _check_skill_md(root, path, text, options, date_rx, cue_rx,
                    git_state):
    """Findings that apply to a SKILL.md and not to the other files of a
    skill. `options` is the `[skill-files]` table over DEFAULTS."""
    rel = path.relative_to(root)
    if not text.startswith('---'):
        return [Finding(
            'NO FRONTMATTER', str(rel),
            "SKILL.md must open with a --- name/description block")]
    findings = []
    # `head` starts on line 1 of the file, so a line number in it is the
    # file's own.
    head = text.split('---', 2)[1]
    problems = _yaml_problems(head)
    for number, _key, problem in problems:
        findings.append(Finding(
            'YAML PARSE', f"{rel}:{number}",
            f"{problem}; the frontmatter does not parse, so Claude Code "
            f"loads the skill with every field dropped"))
    unparsed = {key for _number, key, _problem in problems if key}
    findings += _check_size(rel, text, options['max-lines'],
                            options['max-tokens'])
    if date_rx:
        findings += _check_last_modified(root, rel, text, date_rx,
                                         git_state)
    name_match = FRONTMATTER_NAME.search(head)
    desc_match = FRONTMATTER_DESC.search(head)
    if not name_match:
        findings.append(Finding(
            'NO NAME', str(rel), "frontmatter has no name:"))
        return findings
    if name_match.group(1).strip() != path.parent.name:
        findings.append(Finding(
            'NAME MISMATCH', at_line(rel, head, name_match.start()),
            f"frontmatter name '{name_match.group(1).strip()}' != directory "
            f"'{path.parent.name}'"))
    if not desc_match:
        findings.append(Finding(
            'NO DESCRIPTION', str(rel), "frontmatter has no description:"))
        return findings
    findings += _check_description(
        at_line(rel, head, desc_match.start()),
        desc_match.group(1).strip(), options['desc-max-words'],
        _desc_path(options['rooted-prefixes']))
    findings += _check_frontmatter_extras(rel, head, desc_match, options,
                                          unparsed)
    findings += _check_injection(rel, text)
    findings += _check_needs(rel, text, set(options['needs-tags']), cue_rx,
                             options['needs-cue-tag'])
    return findings


def _skill_recipes(root, cfg):
    """(recipe names, justfile path) from the justfile `recipes` reads: the
    configured one, else the one just finds by default. Returns (None,
    None) when that file does not exist, and the caller then skips `just`
    mentions: either the repo does not use just, or the `recipes` check
    already reports that the configured file is missing."""
    configured = cfg.section('recipes').get('justfile')
    justfile = root / configured if configured else find_justfile(root)
    if justfile is None or not justfile.exists():
        return None, None
    return justfile_recipes(justfile), justfile.relative_to(root).as_posix()


@check('skill-files', order=50,
       reads={'skill-files': (*DEFAULTS, 'frontmatter-keys'),
              'recipes': ('justfile',), 'dates': ('line',)})
def check_skill_files(root, cfg):
    section = cfg.section('skill-files')
    options = {**DEFAULTS, **section}
    if 'allowed-keys' not in section and 'frontmatter-keys' in section:
        options['allowed-keys'] = section['frontmatter-keys']

    # Every configured skills dir, as `skills` reads them: a skill in the
    # second dir is a real skill, and its files are checked too.
    real, skills_dirs = skill_dirs(root, cfg)
    existing = [root / name for name in skills_dirs if (root / name).is_dir()]
    if not existing:
        return []
    recipes, justfile_rel = _skill_recipes(root, cfg)
    prefixes = '|'.join(
        re.escape(prefix) for prefix in options['rooted-prefixes'])
    rooted_rx = re.compile(r'`((?:' + prefixes + r')/[\w./-]+)`')
    markdown_files = sorted({path for skills_dir in existing
                             for path in without_symlinks(
                                 skills_dir.rglob('*.md'), skills_dir)})

    date_rx = dates.line_regex(cfg) if options['last-modified'] else None
    cue = options['needs-cue']
    cue_rx = re.compile(cue) if cue else None
    git_state = {}
    findings = []
    for path in markdown_files:
        rel = path.relative_to(root)
        text = read_text(path)
        findings += _check_relative_links(path, rel, text)
        if recipes is not None:
            findings += _check_recipes(rel, text, recipes, justfile_rel)
        findings += _check_rooted_paths(root, rel, text, rooted_rx)
        findings += _check_skill_mentions(rel, text, real, skills_dirs)
        if path.name == 'SKILL.md':
            findings += _check_skill_md(root, path, text, options,
                                        date_rx, cue_rx, git_state)
    return findings
