"""oldnames: the names from before text portals had that name still work, in
the config, on the command line, in a pin and in the test helpers. The
config is the shape of a real one, helen's, from before the change."""
import io

from factcheck import cli
from factcheck.config import ConfigError
from factcheck.pins import PinError, parse, resolve
from factcheck.testing import Tree, run_check

OLD_CONFIG = '''[scopes]
blocks = ["README.md", "wiki/*.md"]
blocks-exclude = ["wiki/skipped.md"]

[blocks]
dir = ".agents/blocks"
'''
NEW_CONFIG = OLD_CONFIG.replace('blocks', 'portals')
PAGE = '# P\n\n<!-- block:notice -->\nOld text.\n<!-- /block:notice -->\n'


class OldNames(Tree):
    def setUp(self):
        super().setUp()
        for library in ('blocks', 'portals'):
            self.write(f'.agents/{library}/notice.md', 'The notice.\n')
        for page in ('README.md', 'wiki/a.md', 'wiki/skipped.md',
                     'other/b.md'):
            self.write(page, PAGE)

    def run_cli(self, *args, config=OLD_CONFIG):
        self.write('.agents/factcheck', config)
        out = io.StringIO()
        status = cli.main(['--root', str(self.root), '--format=lines', *args],
                          out)
        return status, out.getvalue()

    def test_an_old_config_gives_the_findings_of_a_new_one(self):
        old, new = (self.run_cli('portals', config=config)
                    for config in (OLD_CONFIG, NEW_CONFIG))
        self.assertEqual(old, new)
        self.assertEqual(old[0], 1)
        self.assertEqual([line.split(':')[0] for line
                          in old[1].splitlines() if 'DRIFT' in line],
                         ['PORTAL DRIFT  README.md', 'PORTAL DRIFT  wiki/a.md'])

    def test_config_keys_accepts_the_old_names(self):
        self.assertEqual(self.run_cli('config-keys'),
                         (0, 'config-keys: no findings\n'))
        self.assertIn('[portals] dri', self.run_cli(
            'config-keys', config='[blocks]\ndri = "x"\n')[1])

    def test_the_old_commands_run_the_new_ones(self):
        self.assertEqual(self.run_cli('blocks')[0], 1)
        self.assertIn('PORTAL DRIFT', self.run_cli('blocks')[1])
        page = self.root / 'README.md'
        self.assertEqual(self.run_cli('fix-blocks', str(page))[0], 0)
        self.assertIn('The notice.', page.read_text())
        for old, new in (('blocks', 'portals'), ('fix-blocks', 'fix-portals')):
            self.assertEqual(self.run_cli(old, '--help'),
                             self.run_cli(new, '--help'))

    def test_the_old_name_switches_the_check_off(self):
        self.assertNotIn('DRIFT', self.run_cli('check', '--skip=blocks')[1])
        disabled = OLD_CONFIG + '[checks]\ndisabled = ["blocks"]\n'
        self.assertNotIn('DRIFT', self.run_cli('check', config=disabled)[1])
        self.assertEqual(self.run_cli('blocks', config=disabled)[0], 2)

    def test_both_names_in_one_config_are_an_error(self):
        for config, name in (
                (OLD_CONFIG + '[portals]\ndir = "x"\n', '[blocks]'),
                ('[scopes]\nblocks = ["a.md"]\nportals = ["b.md"]\n',
                 '[scopes] blocks')):
            status, out = self.run_cli('check', config=config)
            self.assertEqual(status, 2, out)
            self.assertIn(f'{name} is the old name of', out)
            self.assertIn('keep one', out)
        with self.assertRaises(ConfigError):
            self.cfg({'blocks': {}, 'portals': {}})

    def test_a_plugin_that_reads_the_old_names_gets_the_new_ones(self):
        cfg = self.cfg({'portals': {'dir': 'x'},
                        'scopes': {'portals': ['README.md']}})
        self.assertEqual(cfg.section('blocks'), {'dir': 'x'})
        self.assertEqual([path.name for path in cfg.scope('blocks')],
                         ['README.md'])

    def test_run_check_takes_the_old_name(self):
        found = run_check('blocks', self.root,
                          {'blocks': {'dir': '.agents/blocks'},
                           'scopes': {'blocks': ['README.md']}})
        self.assertEqual([item.tag for item in found], ['PORTAL DRIFT'])

    def test_the_old_selector_of_a_pin(self):
        pin = {'id': 'x', 'file': 'README.md', 'block': 'notice'}
        self.assertEqual(parse([pin]), [pin])
        self.assertEqual(resolve(self.root, pin)[:2], (4, 4))
        with self.assertRaisesRegex(PinError, 'exactly one'):
            parse([{**pin, 'portal': 'notice'}])
