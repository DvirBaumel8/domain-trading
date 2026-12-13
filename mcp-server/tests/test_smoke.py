"""CR-dist-3 part C: the $0 stdio smoke script passes (child process, canned fixtures, sockets blocked)."""
from __future__ import annotations

import subprocess
import sys
import unittest

from tests import ROOT


class Smoke(unittest.TestCase):
    def test_smoke_script_passes(self):
        p = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'smoke.py')], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('smoke: PASS', p.stdout)


if __name__ == '__main__':
    unittest.main()
