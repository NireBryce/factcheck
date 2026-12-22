"""The package version is written twice: `version` in pyproject.toml,
which pip and pipx install under, and `__version__` in
factcheck/__init__.py, which code running from a checkout can read.
A release that bumps one and not the other installs code that reports
the wrong version, so the two must match."""
import pathlib
import tomllib
import unittest

import factcheck

ROOT = pathlib.Path(__file__).resolve().parents[1]


class VersionInSync(unittest.TestCase):
    def test_pyproject_and_package_versions_match(self):
        with open(ROOT / 'pyproject.toml', 'rb') as handle:
            pyproject = tomllib.load(handle)['project']['version']
        self.assertEqual(
            factcheck.__version__, pyproject,
            "factcheck/__init__.py's __version__ and pyproject.toml's "
            "[project] version differ; bump both together")


if __name__ == '__main__':
    unittest.main()
