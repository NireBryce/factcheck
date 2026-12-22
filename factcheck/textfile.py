"""Reading a text file the way every check does.

A check reads each file in its scope as UTF-8. A file that is not UTF-8
text (a binary file a glob caught, a page saved in another encoding)
raises NotText, which names the file; the runner reports it as a check
that could not run, never as a traceback. Reading through here also keeps
the encoding out of the locale, which `Path.read_text()` would use.

This module is public API: consumers' plugins import `read_text`, as the
README and the plugin guide tell them to, so a changed signature here
breaks them (AGENTS.md, "The plugin API is public")."""


class NotText(UnicodeDecodeError):
    """A file a check read is not UTF-8 text. A UnicodeDecodeError, so a
    check or plugin that already catches that one, to skip a binary file,
    still does."""

    def __init__(self, path, error):
        super().__init__(error.encoding, error.object, error.start,
                         error.end, error.reason)
        self.path = path

    def describe(self, shown_path):
        """The message, naming the file as `shown_path`."""
        return (f"{shown_path} is not UTF-8 text ({self.reason} at byte "
                f"{self.start})")

    def __str__(self):
        return self.describe(self.path)


def read_text(path):
    """The text of `path` (a pathlib.Path, not a str), decoded as UTF-8.
    Raises NotText, naming the file, when it is not UTF-8; an OSError from
    reading it (a missing file, a directory) propagates unchanged."""
    try:
        return path.read_text(encoding='utf-8')
    except UnicodeDecodeError as error:
        raise NotText(path, error) from None
