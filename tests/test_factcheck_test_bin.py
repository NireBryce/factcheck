"""bin/factcheck-test: the executable that runs the suite from outside.

Only the argument path is run here: with no arguments it runs this whole
suite, this file included.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN = ROOT / 'bin' / 'factcheck-test'


class FactcheckTestBin(unittest.TestCase):
    def test_is_executable(self):
        self.assertTrue(os.access(BIN, os.X_OK))

    def test_arguments_select_tests_from_any_directory(self):
        with tempfile.TemporaryDirectory() as elsewhere:
            result = subprocess.run(
                [sys.executable, str(BIN), '-p', 'test_dates.py'],
                cwd=elsewhere, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        self.assertRegex(result.stderr, r'Ran \d+ tests?')
        self.assertTrue(result.stderr.rstrip().endswith('OK'), result.stderr[-500:])


if __name__ == '__main__':
    unittest.main()
