"""Glob-to-regex translation for path-glob semantics.

Every scope and check uses this one translation, so the same glob
matches the same paths everywhere; two translations could disagree, the
kind of mismatch between two copies that factcheck reports in docs.
Semantics: `**/` is zero or more directories, `**` is anything, `*` and
`?` stay within one path segment, `{a,b}` is alternation; brackets are
taken literally."""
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
