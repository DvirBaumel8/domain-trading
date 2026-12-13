"""CR-dist-3 acceptance 1: the vendored copies fail the test when they or the actor sources drift."""
from __future__ import annotations

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from tests import ROOT

spec = importlib.util.spec_from_file_location('sync_core', ROOT / 'scripts' / 'sync_core.py')
sync_core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_core)
SOURCES = sorted({rel for _, _, srcs in sync_core.PLAN for rel, _ in srcs})
IN_MONOREPO = all((sync_core.REPO / rel).exists() for rel in SOURCES)


@unittest.skipUnless(IN_MONOREPO, 'actor sources are only in the monorepo')
class Drift(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.repo, self.out = self.tmp / 'repo', self.tmp / 'vendored'
        for rel in SOURCES:
            (self.repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(sync_core.REPO / rel, self.repo / rel)
        shutil.copytree(sync_core.OUT, self.out)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, path: Path, old: str, new: str):
        text = path.read_text(encoding='utf-8')
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding='utf-8')

    def test_committed_copies_match(self):
        self.assertEqual(sync_core.drift(), [])

    def test_actor_source_change_fails(self):
        self.edit(self.repo / 'apify-actors/bulk-dns-email-auth-checker/src/core.py', "'reject': 35", "'reject': 30")
        self.assertIn('email_core.py: actor source changed since the last sync', sync_core.drift(self.repo, self.out))

    def test_vendored_copy_edit_fails(self):
        self.edit(self.out / 'link_core.py', 'return "5xx"', 'return "server"')
        self.assertIn('link_core.py: vendored copy edited by hand', sync_core.drift(self.repo, self.out))

    def test_ssrf_source_change_fails(self):
        self.edit(self.repo / 'apify-actors/shared/ssrf_guard.py', 'or a.is_unspecified', '')
        self.assertTrue(sync_core.drift(self.repo, self.out))

    def test_unrelated_actor_change_is_not_drift(self):
        self.edit(self.repo / 'apify-actors/bulk-dns-email-auth-checker/src/core.py', "'Google Workspace'), (", "'Google'), (")
        self.assertEqual(sync_core.drift(self.repo, self.out), [])

    def test_missing_name_is_reported(self):
        self.edit(self.repo / 'apify-actors/broken-link-auditor/src/core.py', 'def categorize(', 'def categorise(')
        self.assertTrue(any('not found' in p for p in sync_core.drift(self.repo, self.out)))


if __name__ == '__main__':
    unittest.main()
