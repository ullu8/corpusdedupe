'''Threshold validation tests.'''
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from corpusdedupe.cli import main


class ThresholdGuardTests(unittest.TestCase):
    def test_zero_threshold_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('alpha beta gamma', encoding='utf-8')
            with self.assertRaises(SystemExit) as caught:
                main([str(root), '--threshold', '0', '--db', str(Path(temporary) / 'index.sqlite3')])
            self.assertEqual(caught.exception.code, 2)

    def test_threshold_above_one_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('alpha beta gamma', encoding='utf-8')
            with self.assertRaises(SystemExit) as caught:
                main([str(root), '--threshold', '1.1', '--db', str(Path(temporary) / 'index.sqlite3')])
            self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
