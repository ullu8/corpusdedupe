'''Token shingling and Jaccard similarity helpers.'''
from __future__ import annotations

import hashlib
import re

_WORD_RE = re.compile(r'[a-z0-9]+')


def tokenize(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def shingle_hashes(tokens: list[str], size: int) -> set[int]:
    if size < 1:
        raise ValueError('shingle size must be at least 1')
    if not tokens:
        return set()
    if len(tokens) <= size:
        grams = [' '.join(tokens)]
    else:
        grams = [' '.join(tokens[index:index + size]) for index in range(len(tokens) - size + 1)]
    return {_hash(gram) for gram in grams}


def _hash(value: str) -> int:
    digest = hashlib.blake2b(value.encode('utf-8'), digest_size=8).digest()
    return int.from_bytes(digest, 'big', signed=True)


def jaccard(left: set[int], right: set[int]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    union = len(left | right)
    return len(left & right) / union if union else 0.0


def split_paragraphs(text: str) -> list[str]:
    paragraphs: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            current.append(stripped)
        elif current:
            paragraphs.append(' '.join(current))
            current = []
    if current:
        paragraphs.append(' '.join(current))
    return paragraphs
