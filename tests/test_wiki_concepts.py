#!/usr/bin/env python3
"""Fixture tests for concepts.py and the `scripts/check` check that imports it
(plugins/wiki_concepts.py).

Each test builds a small repo in a temp directory with the two concept
pages and the files their entries point at, breaks one thing, and
asserts that the check or the script reports it. The lint check imports
factcheck, which a bare python3 lacks, so this stubs the two names it uses
(Finding, check) inside a scoped sys.modules patch, so the real factcheck other tests
import is untouched. Pure stdlib; scripts/check runs it.
"""
import dataclasses
import datetime
import importlib.util
import json
import pathlib
import sys
import tempfile
import types
import unittest

from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'wiki' / 'meta' / 'scripts'))
import concepts  # noqa: E402

TODAY = datetime.date.today()
OLD = (TODAY - datetime.timedelta(days=concepts.REVIEW_DAYS + 5)).isoformat()
# Dates inside the review window, newest first, so only the broken thing
# in each test produces a finding.
NEWER = (TODAY - datetime.timedelta(days=1)).isoformat()
NEWISH = (TODAY - datetime.timedelta(days=2)).isoformat()


def entry(term, introduced, checked=None, where='`src.txt`',
          anchor='alpha', definition='A thing the repo does.'):
    return (f'### {term}\n'
            f'_Introduced: {introduced} · Checked: {checked or introduced}_\n'
            f'\n{definition}\n\nWhere: {where}\nAnchor: `{anchor}`\n')


def page(title, entries, swept=None):
    sweep = f'_Last swept for new concepts: {swept}_\n\n' if swept else ''
    return (f'# {title}\n\n_Last modified: 2026-01-01_\n\nIntro.\n\n'
            f'{sweep}## Entries\n\n' + '\n'.join(entries))


class FakeRun:
    """Stands in for subprocess.run: records each call, returns canned
    stdout picked by the call's first distinguishing argument."""

    def __init__(self, replies, returncode=0):
        self.replies = replies
        self.returncode = returncode
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append((argv, kwargs))
        key = 'auth' if 'auth' in argv else 'log' if 'log' in argv else 'p'
        reply = self.replies[key]
        stdout = reply.pop(0) if isinstance(reply, list) else reply
        return types.SimpleNamespace(stdout=stdout, stderr='',
                                     returncode=self.returncode)


SUBSCRIPTION = json.dumps({'loggedIn': True, 'authMethod': 'claude.ai',
                           'apiProvider': 'firstParty',
                           'email': 'someone@example.invalid'})


def load_check():
    """plugins/wiki_concepts.py with factcheck stubbed out."""
    @dataclasses.dataclass(frozen=True)
    class Finding:
        tag: str
        path: str
        message: str
        review: bool = False
        see: str = None

    findings_mod = types.ModuleType('factcheck.findings')
    findings_mod.Finding = Finding
    registry_mod = types.ModuleType('factcheck.registry')
    registry_mod.check = lambda *args, **kwargs: (lambda func: func)
    spec = importlib.util.spec_from_file_location(
        'concepts_check', REPO / 'plugins' / 'wiki_concepts.py')
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {
            'factcheck.findings': findings_mod,
            'factcheck.registry': registry_mod}):
        spec.loader.exec_module(module)
    return module.check_concepts


class Config:
    def __init__(self, words=1000):
        self.words = words

    def section(self, name):
        return {'required-words': self.words} if name == 'siblings' else {}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / 'wiki' / 'concepts').mkdir(parents=True)
        # The check imports concepts.py from the repo it is pointed at.
        scripts = self.root / 'wiki' / 'meta' / 'scripts'
        scripts.mkdir(parents=True)
        (scripts / 'concepts.py').write_text((REPO / 'wiki' / 'meta' / 'scripts' / 'concepts.py').read_text())
        (self.root / 'src.txt').write_text('one\ntwo alpha three\nfour\n')
        self.check = load_check()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, recent, glossary, swept=NEWER):
        (self.root / concepts.RECENT).write_text(
            page('Recent', recent, swept))
        (self.root / concepts.GLOSSARY).write_text(page('Glossary', glossary))

    def run_check(self, words=1000):
        return self.check(self.root, Config(words))

    def hard(self, findings):
        return [finding.message for finding in findings if not finding.review]


class CheckTests(Fixture):
    def test_clean_pages_pass(self):
        self.write([entry('Beta', NEWER), entry('Alpha', NEWISH)],
                   [entry('Gamma', NEWISH)])
        self.assertEqual(self.run_check(), [])

    def test_missing_anchor_fails(self):
        self.write([entry('Beta', '2026-02-01', anchor='gone')], [])
        self.assertTrue(any('anchor `gone`' in message
                            for message in self.hard(self.run_check())))

    def test_missing_where_path_fails(self):
        self.write([entry('Beta', '2026-02-01', where='`src.txt`, `nope.md`')],
                   [])
        self.assertTrue(any('`nope.md` does not exist' in message
                            for message in self.hard(self.run_check())))

    def test_over_cap_fails(self):
        self.write([entry('Beta', '2026-02-01'), entry('Alpha', '2026-01-01')],
                   [])
        # The two-entry page is 36 words.
        self.assertTrue(any('over the 20-word cap' in message
                            for message in self.hard(self.run_check(20))))

    def test_order_and_duplicates_fail(self):
        self.write([entry('Alpha', '2026-01-01'), entry('Beta', '2026-02-01')],
                   [entry('Zeta', '2025-01-01'), entry('alpha', '2025-01-01')])
        messages = self.hard(self.run_check())
        self.assertTrue(any('newest first' in message for message in messages))
        self.assertTrue(any('alphabetical' in message for message in messages))
        self.assertTrue(any('also an entry' in message for message in messages))

    def test_malformed_entry_fails(self):
        self.write(['### Bare\n\nNo dates or pointers.\n'], [])
        messages = self.hard(self.run_check())
        self.assertTrue(any('_Introduced' in message for message in messages))
        self.assertTrue(any('Where:' in message for message in messages))

    def test_future_date_fails(self):
        future = (TODAY + datetime.timedelta(days=3)).isoformat()
        self.write([entry('Beta', '2026-01-01', checked=future)], [])
        self.assertTrue(any('in the future' in message
                            for message in self.hard(self.run_check())))

    def test_stale_check_is_review_only(self):
        self.write([entry('Beta', '2025-01-01', checked=OLD)], [])
        findings = self.run_check()
        self.assertEqual(self.hard(findings), [])
        self.assertTrue(any(finding.review and 'Beta' in finding.message
                            for finding in findings))

    def test_old_sweep_is_review_only(self):
        self.write([entry('Beta', NEWER)], [], swept=OLD)
        findings = self.run_check()
        self.assertEqual(self.hard(findings), [])
        self.assertTrue(any(finding.review and 'swept' in finding.message
                            for finding in findings))

    def test_missing_or_future_sweep_fails(self):
        self.write([entry('Beta', NEWER)], [], swept=None)
        self.assertTrue(any('_Last swept' in message
                            for message in self.hard(self.run_check())))
        future = (TODAY + datetime.timedelta(days=3)).isoformat()
        self.write([entry('Beta', NEWER)], [], swept=future)
        self.assertTrue(any('in the future' in message
                            for message in self.hard(self.run_check())))


class BillingGuardTests(unittest.TestCase):
    """`review` and `suggest` must refuse anything but a subscription
    login, and must not hand the child an API key."""

    def setUp(self):
        self.which = concepts.shutil.which
        concepts.shutil.which = lambda name: '/bin/claude'

    def tearDown(self):
        concepts.shutil.which = self.which

    def test_subscription_login_passes_and_strips_billing_env(self):
        run = FakeRun({'auth': SUBSCRIPTION})
        environ = {'ANTHROPIC_API_KEY': 'x', 'CLAUDE_CODE_USE_BEDROCK': '1',
                   'HOME': '/home/someone'}
        self.assertEqual(concepts.check_subscription(run, environ),
                         '/bin/claude')
        child = run.calls[0][1]['env']
        self.assertNotIn('ANTHROPIC_API_KEY', child)
        self.assertNotIn('CLAUDE_CODE_USE_BEDROCK', child)
        self.assertEqual(child['HOME'], '/home/someone')

    def test_api_key_and_cloud_logins_are_refused(self):
        for status in ({'loggedIn': True, 'authMethod': 'api_key',
                        'apiProvider': 'firstParty'},
                       {'loggedIn': True, 'authMethod': 'claude.ai',
                        'apiProvider': 'bedrock'},
                       {'loggedIn': False}):
            run = FakeRun({'auth': json.dumps(status)})
            with self.assertRaises(concepts.ModelUnavailable):
                concepts.check_subscription(run, {})

    def test_refusal_does_not_print_identity(self):
        status = dict(json.loads(SUBSCRIPTION), authMethod='api_key')
        run = FakeRun({'auth': json.dumps(status)})
        with self.assertRaises(concepts.ModelUnavailable) as caught:
            concepts.check_subscription(run, {})
        self.assertNotIn('example.invalid', str(caught.exception))

    def test_no_json_is_refused(self):
        with self.assertRaises(concepts.ModelUnavailable):
            concepts.check_subscription(FakeRun({'auth': 'not json'}), {})

    def test_call_loads_no_settings_and_strips_billing_env(self):
        run = FakeRun({'p': json.dumps({'result': 'KEEP Beta'})})
        reply = concepts.call_model('/bin/claude', 'sys', 'text', run,
                                    {'ANTHROPIC_API_KEY': 'x'})
        self.assertEqual(reply, 'KEEP Beta')
        argv, kwargs = run.calls[0]
        self.assertEqual(argv[argv.index('--setting-sources') + 1], '')
        self.assertEqual(argv[argv.index('--tools') + 1], '')
        self.assertNotIn('ANTHROPIC_API_KEY', kwargs['env'])

    def test_call_error_raises(self):
        run = FakeRun({'p': json.dumps({'is_error': True, 'result': 'x'})})
        with self.assertRaises(concepts.ModelUnavailable):
            concepts.call_model('/bin/claude', 'sys', 'text', run, {})


class ModelPassTests(Fixture):
    def test_review_flags_if_any_run_flags(self):
        self.write([entry('Beta', '2025-01-01', checked=OLD),
                    entry('Alpha', '2025-01-01', checked=OLD)], [])
        replies = iter(['KEEP Beta\nKEEP Alpha',
                        'REWORD beta: timing differs\nKEEP Alpha',
                        'KEEP Beta\nKEEP Alpha'])
        report = concepts.review(self.root, TODAY, concepts.REVIEW_DAYS,
                                 False, 3, lambda system, text: next(replies))
        self.assertIn('FLAGGED Beta (1/3 runs)', report)
        self.assertIn('  REWORD: timing differs', report)
        self.assertIn('KEEP in every run: Alpha', report)

    def test_review_reports_missing_verdicts(self):
        self.write([entry('Beta', '2025-01-01', checked=OLD)], [])
        report = concepts.review(self.root, TODAY, concepts.REVIEW_DAYS,
                                 False, 2, lambda system, text: 'chatter')
        self.assertIn('UNANSWERED Beta (verdict in 0/2 runs): check it '
                      'yourself', report)

    def test_review_with_nothing_due_asks_nothing(self):
        self.write([entry('Beta', NEWER)], [])

        def ask(system, text):
            raise AssertionError('asked the model with nothing due')
        self.assertEqual(concepts.review(self.root, TODAY,
                                         concepts.REVIEW_DAYS, False, 3, ask),
                         [])

    def test_added_lines_groups_dedupes_and_caps(self):
        log = ('diff --git a/AGENTS.md b/AGENTS.md\n+++ b/AGENTS.md\n'
               '+A new **rung** rule.\n+A new **rung** rule.\n+\n'
               ' context line\n-removed line\n'
               '+++ /dev/null\n+ignored\n'
               '+++ b/.agents/rules/x.md\n+Second file line.\n')
        text, truncated = concepts.added_lines(
            self.root, '2026-01-01', FakeRun({'log': log}))
        self.assertEqual(text, '== AGENTS.md\nA new **rung** rule.\n\n'
                               '== .agents/rules/x.md\nSecond file line.')
        self.assertFalse(truncated)
        long_log = '+++ b/AGENTS.md\n' + ''.join(
            f'+{"word " * 1000}{index}\n' for index in range(10))
        _, truncated = concepts.added_lines(self.root, '2026-01-01',
                                            FakeRun({'log': long_log}))
        self.assertTrue(truncated)

    def test_suggest_drops_terms_already_defined(self):
        self.write([entry('Beta', NEWER)], [])
        run = FakeRun({'log': '+++ b/AGENTS.md\n+Uses a gamma line.\n'})
        reply = ('CANDIDATE Gamma line: AGENTS.md -- a marker\n'
                 'CANDIDATE beta: AGENTS.md -- already defined\nnoise')
        candidates, _ = concepts.suggest(self.root, '2026-01-01',
                                         lambda system, text: reply, run)
        self.assertEqual(candidates,
                         ['CANDIDATE Gamma line: AGENTS.md -- a marker'])

    def test_suggest_with_no_additions_asks_nothing(self):
        def ask(system, text):
            raise AssertionError('asked the model with no additions')
        self.assertEqual(concepts.suggest(self.root, '2026-01-01', ask,
                                          FakeRun({'log': ''})), ([], False))

    def test_swept_stamp(self):
        text = page('Recent', [], swept=OLD)
        self.assertEqual(concepts.swept_date(text), OLD)
        self.assertEqual(concepts.swept_date(concepts.stamp_swept(text, TODAY)),
                         TODAY.isoformat())


class ScriptTests(Fixture):
    def test_round_trip_is_lossless(self):
        text = page('Recent', [entry('Beta', '2026-02-01'),
                               entry('Alpha', '2026-01-01')])
        head, entries = concepts.split_page(text)
        self.assertEqual(concepts.join_page(head, entries), text)

    def test_rotate_moves_oldest_alphabetically(self):
        recent = page('Recent', [entry('Newest', '2026-03-01'),
                                 entry('Middle', '2026-02-01'),
                                 entry('Oldest', '2026-01-01')])
        glossary = page('Glossary', [entry('Aardvark', '2025-01-01'),
                                     entry('Zebra', '2025-01-01')])
        limit = concepts.words(page('Recent', [entry('Newest', '2026-03-01')]))
        new_recent, new_glossary, moved = concepts.rotate(
            recent, glossary, limit, TODAY)
        self.assertEqual(moved, ['Oldest', 'Middle'])
        self.assertLessEqual(concepts.words(new_recent), limit)
        terms = [item.term for item in concepts.split_page(new_glossary)[1]]
        self.assertEqual(terms, ['Aardvark', 'Middle', 'Oldest', 'Zebra'])
        self.assertIn(f'_Last modified: {TODAY.isoformat()}_', new_glossary)

    def test_word_limit_reads_the_config_wherever_factcheck_finds_it(self):
        self.assertEqual(concepts.word_limit(self.root),
                         concepts.DEFAULT_WORD_LIMIT)
        config_file = self.root / '.agents' / '.factcheck'
        config_file.parent.mkdir()
        config_file.write_text('[siblings]\nrequired-words = 42\n')
        self.assertEqual(concepts.word_limit(self.root), 42)

    def test_rotate_under_cap_changes_nothing(self):
        recent = page('Recent', [entry('Only', '2026-01-01')])
        glossary = page('Glossary', [])
        self.assertEqual(concepts.rotate(recent, glossary, 10_000, TODAY),
                         (recent, glossary, []))

    def test_brief_lists_only_due_entries_with_context(self):
        self.write([entry('Fresh', TODAY.isoformat()),
                    entry('Stale', '2025-01-01', checked=OLD)], [])
        output = concepts.brief(self.root, TODAY, concepts.REVIEW_DAYS, False)
        self.assertIn('## Stale', output)
        self.assertNotIn('## Fresh', output)
        self.assertIn('two alpha three', output)

    def test_checked_stamps_only_named_entries(self):
        text = page('Recent', [entry('Beta', '2025-01-01', checked=OLD),
                               entry('Alpha', '2025-01-01', checked=OLD)])
        new_text, found = concepts.stamp_checked(text, {'Beta'}, TODAY)
        self.assertEqual(found, ['Beta'])
        entries = {item.term: item for item in concepts.split_page(new_text)[1]}
        self.assertEqual(entries['Beta'].checked, TODAY.isoformat())
        self.assertEqual(entries['Alpha'].checked, OLD)


if __name__ == '__main__':
    unittest.main(verbosity=1)
