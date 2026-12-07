import os
from pathlib import Path
import subprocess
import sys
import unittest


class ApplicationTests(unittest.TestCase):
    def run_app(self, *args):
        # The same behavioral tests exercise source and the installed executable.
        executable = os.environ.get('PACKAGE_EXAMPLE_BIN')
        command = [executable] if executable else [
            sys.executable, str(Path(__file__).resolve().parents[1] / 'src/package-example')]
        return subprocess.run(command + list(args), text=True, capture_output=True)

    # Bugs caught: 0, False positives: 0
    def test_default_greeting(self):
        result = self.run_app()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'Hello, world!\n')

    # Bugs caught: 0, False positives: 0
    def test_name_preserves_spaces_and_unicode(self):
        result = self.run_app('--name', 'Arch user 世界')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, 'Hello, Arch user 世界!\n')

    # Bugs caught: 0, False positives: 0
    def test_help(self):
        result = self.run_app('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--name', result.stdout)

    # Bugs caught: 0, False positives: 0
    def test_unknown_argument_fails(self):
        result = self.run_app('--missing-option')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unrecognized arguments', result.stderr)
