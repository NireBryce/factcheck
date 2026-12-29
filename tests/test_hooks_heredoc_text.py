"""Tests of .agents/hooks/heredoc_text.py, which leaves out the here-documents
that nothing runs, and of the git guard on commands that have one."""
import re
import types
import unittest

from .hook_fixtures import (
    GIT_GUARD,
    HOOKS,
    GuardCase,
    bash_payload,
    decision,
    git,
    needs_jq,
    run_guard,
)

# Run from its source, so that no __pycache__ appears beside the hooks.
heredoc_text = types.ModuleType('heredoc_text')
exec((HOOKS / 'heredoc_text.py').read_text(encoding='utf-8'),
     heredoc_text.__dict__)

BODY = 'Run `git checkout -f main` or git reset --hard.\ngit clean -fd'
# The lines that open a here-document of text. The first four are from
# commands that agents ran in this repository, with shorter paths.
TEXT = (
    "cat > $S/pr89.md <<'EOF'",
    "cd /tmp/wt && python3 - <<'EOF'",
    "S=/tmp/x; cat > $S/msg.txt <<'EOF'",
    "git add a.py && scripts/ship.py commit -- a.py <<'EOF' || exit 1",
    "python3 -I - \"$S\" <<'EOF'", "PYTHONPATH=$H python3 - <<'EOF'",
    "git -C /tmp/wt commit -q -F - -- a.py <<'EOF'",
    "gh pr create --title x --body-file - <<'EOF'",
    "tee -a notes.md <<\"EOF\"", "cat <<-'EOF'",
)
# (the lines around the body, before and after)
CODE = (
    ("bash <<'EOF'", ''), ("ssh host <<'EOF'", ''),
    ("cat <<'EOF' | bash", ''), ("cat <<EOF", ''),
    ("bash -c \"$(cat <<'EOF'", ')"'),
    ("cat > $S/run.sh <<'EOF'", 'bash $S/run.sh'),
    ("cat > $S/run.sh <<'EOF'", '/bin/sh $S/run.sh'),
    ("cat > $S/run.sh <<'EOF'", '. $S/run.sh'),
    ("cat > $S/run <<'EOF'", '$S/run'),
    ("cat > run <<'EOF'", 'true && ./run'),
    ("cat > \"$S/run\" <<'EOF'", '"$S/run" --now'),
    ("cat > run <<'EOF'", 'chmod +x run'),
    ("cat > Makefile <<'EOF'", 'make all'),
    ("python3 - > run.sh <<'EOF'", 'sh run.sh'),
    ("# cat <<'EOF'", ''), ("true # && cat <<'EOF'", ''),
    ("bash \\\ncat <<'EOF'", ''),
    ("echo \"a && cat <<'EOF'", '"'),
    ("cat <<'EOF' <<'END'", 'END'),
    ("cat <<'OTHER'", ''),
)


def with_body(opener, after='', body=BODY):
    end = '\tEOF' if '<<-' in opener else 'EOF'
    return '\n'.join([opener, body, end, *([after] if after else [])])


class Strip(unittest.TestCase):
    def test_text_is_left_out(self):
        for opener in TEXT:
            with self.subTest(opener=opener):
                self.assertEqual(
                    heredoc_text.strip(with_body(opener, 'git status')),
                    re.sub(r""" <<-?['"]EOF['"]""", '', opener)
                    + '\ngit status')

    def test_what_can_run_stays(self):
        for opener, after in CODE:
            command = with_body(opener, after)
            with self.subTest(command=command):
                self.assertEqual(heredoc_text.strip(command), command)

    def test_python_that_starts_a_program_stays(self):
        for line in ('import subprocess', 'os.system("git reset --hard")',
                     'os.popen("git clean -fd")', 'exec(text)',
                     'from os import system as start'):
            for opener, after in (("python3 - <<'EOF'", ''),
                                  ("cat > x.py <<'EOF'", 'python3 x.py')):
                command = with_body(opener, after, line)
                with self.subTest(command=command):
                    self.assertEqual(heredoc_text.strip(command), command)

    def test_each_here_document_is_judged_alone(self):
        text = with_body("cat > a.md <<'EOF'")
        code = with_body("python3 - <<'EOF'", body='import subprocess')
        self.assertEqual(heredoc_text.strip(f'{text}\n{code}'),
                         f'cat > a.md\n{code}')

    def test_words_that_look_like_a_start_do_not_count(self):
        body = f'text = "an empty, executable file system"\n{BODY}'
        self.assertEqual(
            heredoc_text.strip(with_body("python3 - <<'EOF'", body=body)),
            'python3 -')

    def test_an_opener_inside_a_body_that_stays_is_text(self):
        command = "bash <<'END'\ncat <<'EOF'\ngit reset --hard\nEOF\nEND"
        self.assertEqual(heredoc_text.strip(command), command)


@needs_jq
class GuardWithHeredocs(GuardCase):
    script = GIT_GUARD

    def test_text_that_mentions_git_gets_no_answer(self):
        repo = self.repo()
        git(repo, 'switch', '-q', '-c', 'feat')
        (repo / 'tracked.txt').write_text('changed\n')
        self.assertAllSilent(self.script,
                             [with_body(opener) for opener in TEXT], cwd=repo)

    def test_what_can_run_is_still_checked(self):
        repo = self.repo()
        for opener, after in CODE:
            self.assertIsNotNone(
                self.verdict(with_body(opener, after), repo), opener)

    def test_a_command_beside_the_text_is_still_checked(self):
        repo = self.repo()
        (repo / 'tracked.txt').write_text('changed\n')
        for opener in TEXT:
            # An ask where the command first goes to a folder that is not there.
            self.assertIn(self.verdict(
                with_body(opener, 'git reset --hard'), repo), ('ask', 'deny'))

    def verdict(self, command, repo):
        return decision(run_guard(self.script, bash_payload(command, repo)))


if __name__ == '__main__':
    unittest.main()
