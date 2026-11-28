# Steps 4–6 implementation evidence

## Step 4 — extraction parity

Cached corpus ingestion and evidence aggregation now have ordinary Python callable boundaries. No notebook is parsed/executed by the runtime. Inputs/outputs are explicit; Kaikki and installed CAMeL reads remain deliberate local dependencies. Optional frequency reporting is independent of lexical finalization.

The isolated full legacy-profile computation reproduced:

| Table | Shape | Differences |
|---|---|---|
| Merged corpus | 77,885 × 24 | Exact dataframe equality |
| Frozen vocabulary | 4,875 × 34 | Zero per-column serialized-value differences |
| Frozen occurrences | 77,885 × 39 | Zero per-column serialized-value differences |

Evidence: ignored `builds/step04-parity-recovered/parity-verification.json`, verified by `tools/compare_cached.py`. Both completed pickles, merged CSV, normalized QAC and frequency report were retained from the isolated run. The optional duplicate nested CSV export consumed excessive memory and was interrupted **after** the parity tables were saved; that interrupted build is not a complete stage. Its preserved tables are explicitly recovered parity evidence, not a candidate release. CSV duplication is now opt-in and its writer streams rows rather than allocating all nested serialized strings at once.

Production inputs, manual decisions and old outputs were not overwritten. No authenticated requests or audio downloads were made. Structural contracts reject duplicate/null/noninteger coordinates and incomplete QAC/QF coordinate sets; QF cache has no Arabic text, so these guards cannot independently certify its English gloss semantics or detect a count-preserving English-only permutation.
