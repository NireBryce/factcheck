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
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith('**/', i):
            out.append('(?:.*/)?')
            i += 3
            continue
        if pattern.startswith('**', i):
            out.append('.*')
            i += 2
            continue
        if c == '*':
            out.append('[^/]*')
        elif c == '?':
            out.append('[^/]')
        elif c == '{':
            end = pattern.find('}', i)
            if end < 0:
                out.append(re.escape(c))
            else:
                alts = pattern[i + 1:end].split(',')
                out.append('(?:' + '|'.join(re.escape(a) for a in alts) + ')')
                i = end + 1
                continue
        else:
            out.append(re.escape(c))
        i += 1
    return re.compile(''.join(out) + r'\Z')
