# corpusdedupe

`corpusdedupe` removes near-duplicate paragraphs from text corpora. It tokenizes
each paragraph into word shingles, stores them in SQLite, and compares candidates
with Jaccard similarity.

```sh
python -m corpusdedupe corpus/ --shingle 5 --threshold 0.9
```

The command prints a summary and duplicate pairs. Use `--write-clean out/` to
write copies without duplicate paragraphs, and `--json` for machine-readable
output.

Tests:

```sh
python -m unittest discover -s tests
```
