"""Run every tests/test_*.py file in its own process, several at a time.

    python3 tests/run_parallel.py            # the whole suite
    TEST_JOBS=4 python3 tests/run_parallel.py

Why: `unittest discover` runs the files one after another. Four of them
(test_hooks, test_ship, test_worktree, test_git_env_isolation) spend their
time starting bash, git and jq in throwaway repos, and together took about
36 of the suite's ~43 seconds on a 16-core host. The files share no state
(each builds its own temp repos), so running them side by side makes wall
time the slowest file instead of the sum. Every test still runs once.

Each file runs as `python3 -m unittest discover -s tests -t . -p <file>`
from the repo root, the same invocation `scripts/check` used for the whole
directory. A passing file prints nothing. A failing file's output is
printed after the run, in file-name order, under a `FAILED:` header.
Exit status is 0 when every file passed and 1 otherwise. TEST_JOBS caps the
process count (default: CPU count).

To run one module or one test, use `python3 -m unittest tests.test_links`;
this runner always runs the whole suite.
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
    # `test*.py` is unittest discover's default pattern, so no file the
    # serial run would have found is skipped here.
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
