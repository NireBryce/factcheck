"""Translates a path glob to a regex.

The scopes and the `caps`, `rules` and `no-faces` checks use this
translation, so a glob matches the same paths in each. Two settings do not
use it: a glob under `[counts.counters]` goes to `Path.glob`, and
`[fix-refs] exclude` to `fnmatch`. In a glob, `**/` is zero or more
directories, `**` is anything, `*` and `?` stay within one path segment,
`{a,b}` is alternation; brackets are taken literally."""
import re


def glob_regex(pattern):
    """A repo-relative path glob as a compiled regex. The regex ends in
    `\\Z`, so `.match(rel_path)`, which every caller uses, tests the whole
    path."""
    out, index = [], 0
    while index < len(pattern):
        char = pattern[index]
        if pattern.startswith('**/', index):
            out.append('(?:.*/)?')
            index += 3
            continue
        if pattern.startswith('**', index):
            out.append('.*')
            index += 2
            continue
        if char == '*':
            out.append('[^/]*')
        elif char == '?':
            out.append('[^/]')
        elif char == '{':
            end = pattern.find('}', index)
            if end < 0:
                out.append(re.escape(char))
            else:
                alts = pattern[index + 1:end].split(',')
                choices = '|'.join(re.escape(alt) for alt in alts)
                out.append('(?:' + choices + ')')
                index = end + 1
                continue
        else:
            out.append(re.escape(char))
        index += 1
    return re.compile(''.join(out) + r'\Z')
