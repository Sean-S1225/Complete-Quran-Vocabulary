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

## Step 5 — approved identity/migration design

`docs/IDENTITY_POLICY.md` records Astra High adjudication of the exact frozen-source
policy and verified coordinates. Only specifically governed bound PRON stems are
excluded; conjunction/interrogative/emphatic prefixes remain compatible with
independent pronouns. Six enumerated aliases preserve observed forms. Fifteen
numbered QAC homographs and unresolved `hiyaho` remain distinct. Unknown forms or
morphology signatures fail closed. This is an isolated-candidate policy, not expert
certification or an Anki collection migration.

## Step 6 — corrected candidate and inspected deltas

Completed isolated candidate: `builds/step06-corrected/result/`. Its immutable
`manifest.json` records sources, computation code and output hashes. Output hashes
were checked after completion, and source hashes still match the original files.
No production dataset, review CSV, final lexicon, media or APKG was replaced.

| Check | Result |
|---|---|
| Selected segments | 77,885 → 75,975 (1,910 bound exclusions) |
| Lexical IDs | 4,875 → 4,843 (26 complete retirements, six aliases) |
| Aliased occurrences | 254; original and canonical IDs retained in coordinate map |
| Included orthographic coordinates | 75,489 |
| Literal negative gloss `None` | All five restored; `maA` gains two and `laA` three in evidence |
| Auxiliary orthography | 208 extra-nun tokens quarantined; validated Tanzil strings retained separately from raw QuranMorph |
| Normalization-only display differences | Inventory contains 6,191 total raw-string differences; these are not 6,191 textual errors |
| Textual reconciliation | Two QAC/Tanzil residuals and two ordinary-alef QuranMorph spelling exceptions remain explicit; unknown source mismatches rejected |
| Homographs | All 15 numerical QAC IDs retained |
| Frequency | Counts sum to selected population; rank by count then exact ID; 4,792 ranks changed |
| Missing roots | 186 pandas `nan` → empty-string changes, no changed root meanings |

The **authoritative review-planning map** is
`identity_migration_verified.csv`, referenced/hashed in
`candidate-verification.json`. It supplements the original build's provisional
`identity_migration.csv`: inspection corrected the latter's review flag for merge
survivors that gained predecessor occurrences without losing their own. Future
builds generate the corrected summary directly. Both original and derivative
evidence are preserved. The verified table has 4,837 unchanged IDs, 26 retirements,
six aliases and six population-changed survivors. No acceptance/history is
inherited automatically. Six survivors have canonical counts 68/135/442/86/2/7
for `>anaA`, `>antumo`, `humo`, `naHonu`, `humaA`, `hun~a` respectively.

Field-by-field change lists are retained locally in `candidate-verification.json`.
Astra High independently reconciled the policy, mapping, survivor counts and narrow
`maA`/`laA` evidence changes. Normalize missing-value representation before comparing
review fingerprints; neither missing-root formatting nor rank changes warrant
blanket linguistic rereview. Changed identity/sense evidence still does.

Full source/corpus semantics are not certified by these structural checks. QF's
cached CSV has no Arabic token column, so arbitrary English-only permutations need
independent semantic evidence. Corrected morphology/headword/plural/definition
selection (steps 7–8), context/audio, actual Anki migration and rights clearance
remain open. In particular the old 04 notebook still reads legacy root-level
inputs; do not mix those with these candidate tables or call the old APKG current.
