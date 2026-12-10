"""Run the test suite with one process per test file.

    python3 tests/run_parallel.py
    TEST_JOBS=4 python3 tests/run_parallel.py

`unittest discover` runs test files one after another. This runner starts
one `python3 -m unittest discover -s tests -t . -p <file>` process for each
file matching `tests/test*.py`, at most TEST_JOBS at a time (default: the
number of CPUs available to the process), so a run takes as long as its
slowest file. The files share no state: each builds its own temporary
repositories. Every test runs once.

A passing file prints nothing. After all files finish, each failing file's
output is printed in file-name order under a `=== FAILED: <file> (exit
<status>) ===` header, followed by a one-line summary. The exit status is 0
if every file passed and 1 otherwise. On Python 3.12 and later a file in
which discovery finds no tests exits non-zero, so it counts as failing.

To run a single module or test, use `python3 -m unittest tests.test_links`.
This runner always runs the whole suite.
"""
import concurrent.futures
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'


def run_file(test_file):
    """Run one test file; return (name, exit status, combined output)."""
    result = subprocess.run(
        [sys.executable, '-m', 'unittest', 'discover',
         '-s', 'tests', '-t', '.', '-p', test_file.name],
        cwd=ROOT, capture_output=True, text=True)
    return test_file.name, result.returncode, result.stdout + result.stderr


def main():
    # unittest discover's default pattern, so this finds the same files
    # a serial `discover` run would.
    test_files = sorted(TESTS.glob('test*.py'))
    available = (len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity')
                 else os.cpu_count())
    jobs = int(os.environ.get('TEST_JOBS') or available or 1)
    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(run_file, test_files))
    failed = [result for result in results if result[1] != 0]
    for name, status, output in failed:
        print(f'=== FAILED: {name} (exit {status}) ===')
        print(output)
    elapsed = time.monotonic() - started
    print(f'{len(results) - len(failed)}/{len(results)} test files passed '
          f'in {elapsed:.1f}s ({jobs} processes)')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
