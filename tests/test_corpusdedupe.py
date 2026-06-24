'''Tests for corpusdedupe.'''
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from corpusdedupe.cli import main
from corpusdedupe.shingles import jaccard, shingle_hashes, split_paragraphs, tokenize
from corpusdedupe.store import ParagraphStore


class ShingleTests(unittest.TestCase):
    def test_split_paragraphs_handles_blank_lines(self):
        text = '''First line
continues here.

Second paragraph.
'''
        self.assertEqual(split_paragraphs(text), ['First line continues here.', 'Second paragraph.'])

    def test_shingle_hashes_are_stable(self):
        tokens = tokenize('Alpha beta gamma delta')
        self.assertEqual(shingle_hashes(tokens, 2), shingle_hashes(tokens, 2))
        self.assertEqual(len(shingle_hashes(tokens, 2)), 3)

    def test_jaccard_bounds(self):
        left = shingle_hashes(tokenize('alpha beta gamma'), 2)
        right = shingle_hashes(tokenize('alpha beta delta'), 2)
        self.assertEqual(jaccard(left, left), 1.0)
        self.assertLess(jaccard(left, right), 1.0)
        self.assertEqual(jaccard(set(), set()), 1.0)


class StoreTests(unittest.TestCase):
    def test_candidate_ids_finds_shared_shingles(self):
        with ParagraphStore(':memory:') as store:
            first = store.add_paragraph('a.txt', 1, 'alpha beta gamma', shingle_hashes(tokenize('alpha beta gamma'), 2))
            second = store.add_paragraph('a.txt', 2, 'alpha beta delta', shingle_hashes(tokenize('alpha beta delta'), 2))
            candidates = store.candidate_ids(shingle_hashes(tokenize('alpha beta epsilon'), 2))
            self.assertIn(first, candidates)
            self.assertIn(second, candidates)
            self.assertEqual(store.count_paragraphs(), 2)


class CliTests(unittest.TestCase):
    def test_cli_writes_clean_corpus(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('''alpha beta gamma delta epsilon zeta

unique words here for another paragraph
''', encoding='utf-8')
            (root / 'b.md').write_text('''alpha beta gamma delta epsilon zeta

other distinct content stays
''', encoding='utf-8')
            database = Path(temporary) / 'index.sqlite3'
            clean = Path(temporary) / 'clean'
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), '--shingle', '3', '--threshold', '0.8', '--db', str(database), '--write-clean', str(clean), '--json'])
            self.assertEqual(code, 0)
            report = json.loads(buffer.getvalue())
            self.assertEqual(report['scanned'], 4)
            self.assertEqual(len(report['duplicates']), 1)
            self.assertTrue((clean / 'a.txt').exists())
            self.assertTrue((clean / 'b.md').exists())

    def test_threshold_must_be_positive(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('one two three', encoding='utf-8')
            with self.assertRaises(SystemExit) as caught:
                main([str(root), '--threshold', '0', '--db', str(Path(temporary) / 'index.sqlite3')])
            self.assertEqual(caught.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
