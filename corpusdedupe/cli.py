'''Command line entry point for corpus near-duplicate removal.'''
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .shingles import jaccard, shingle_hashes, split_paragraphs, tokenize
from .store import ParagraphStore

TEXT_SUFFIXES = {'.txt', '.md'}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='corpusdedupe', description='Remove near-duplicate paragraphs from a text corpus.')
    parser.add_argument('corpus', type=Path)
    parser.add_argument('--shingle', type=int, default=5, help='words per shingle')
    parser.add_argument('--threshold', type=float, default=0.9, help='minimum Jaccard similarity')
    parser.add_argument('--db', type=Path, default=Path('.corpusdedupe.sqlite3'), help='SQLite index path')
    parser.add_argument('--write-clean', type=Path, help='write deduplicated copies here')
    parser.add_argument('--json', action='store_true', help='emit a JSON report')
    return parser


def iter_text_files(root: Path):
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def validate_args(args: argparse.Namespace) -> None:
    if args.shingle < 1:
        raise ValueError('--shingle must be at least 1')
    if not 0.0 < args.threshold <= 1.0:
        raise ValueError('--threshold must be in (0, 1]')
    if not args.corpus.is_dir():
        raise ValueError('corpus must be a directory')


def dedupe(args: argparse.Namespace) -> dict:
    validate_args(args)
    duplicates: list[dict] = []
    kept_by_file: dict[str, list[str]] = {}
    scanned = 0
    with ParagraphStore(args.db) as store:
        for path in iter_text_files(args.corpus):
            relative = path.relative_to(args.corpus).as_posix()
            text = path.read_text(encoding='utf-8', errors='replace')
            kept: list[str] = []
            for ordinal, paragraph in enumerate(split_paragraphs(text), start=1):
                scanned += 1
                hashes = shingle_hashes(tokenize(paragraph), args.shingle)
                best_id = None
                best_score = 0.0
                for candidate_id in store.candidate_ids(hashes):
                    score = jaccard(hashes, store.get_shingles(candidate_id))
                    if score > best_score:
                        best_id = candidate_id
                        best_score = score
                if best_id is not None and best_score >= args.threshold:
                    original = store.get_paragraph(best_id)
                    if original is None:
                        continue
                    duplicates.append({
                        'source': relative,
                        'ordinal': ordinal,
                        'duplicate_of': {'source': original['source'], 'ordinal': original['ordinal']},
                        'score': round(best_score, 4),
                    })
                else:
                    store.add_paragraph(relative, ordinal, paragraph, hashes)
                    kept.append(paragraph)
            kept_by_file[relative] = kept
    if args.write_clean is not None:
        write_clean(args.write_clean, kept_by_file)
    return {
        'scanned': scanned,
        'kept': scanned - len(duplicates),
        'files': len(kept_by_file),
        'duplicates': duplicates,
    }


def write_clean(root: Path, kept_by_file: dict[str, list[str]]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for relative, paragraphs in kept_by_file.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        body = (chr(10) + chr(10)).join(paragraphs)
        if body:
            body += chr(10)
        target.write_text(body, encoding='utf-8')


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        report = dedupe(args)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print('scanned %d paragraphs in %d files' % (report['scanned'], report['files']))
        print('kept %d paragraphs; removed %d duplicates' % (report['kept'], len(report['duplicates'])))
        for item in report['duplicates']:
            source = item['duplicate_of']['source']
            ordinal = item['duplicate_of']['ordinal']
            print('%s:%d ~ %s:%d (%.3f)' % (item['source'], item['ordinal'], source, ordinal, item['score']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
