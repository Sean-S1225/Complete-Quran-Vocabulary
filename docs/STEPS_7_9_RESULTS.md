# Steps 7–9 — implementation and evidence

## Scope and policy

The goal is to remove unsupported automatic lexical promotion, make source/context
alignment inspectable, and extract Notebook 04 into callable stages. This is not
completion of the human linguistic review or permission to publish/import a deck.
`LEXICAL_POLICY.md` records the Astra-adjudicated conventions and negative gold
oracles. No new production citation/sense/plural adjudications were approved.

## Step 7 extraction baseline

Ordinary Python stages now live in `finalize/legacy.py`, `context/legacy.py`,
`media/legacy.py` and `anki/legacy.py`. Context, lexical finalization, occurrence
selection, media resolution and package construction have explicit boundaries.
The legacy implementation is a characterization/reference path, not the corrected
candidate generator. Media/package construction is explicit/lazy; import and
finalization do not make network calls. Existing model/deck IDs, 16-field order,
GUID namespace, model constructor and templates are preserved.

A full offline function replay against the original snapshots produced exact
value parity with retained audit artifacts:

| Table | Rows × columns | Differences |
|---|---:|---:|
| Final lexicon | 4,875 × 31 | 0 |
| Orthographic context map | 77,429 × 11 | 0 |

Evidence: ignored `builds/step07-parity/result/parity.json`; reproduction command:

```bash
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python tools/check_finalize_parity.py "$PWD" "$PWD/builds/new-parity-output"
```

Use a new output directory; existing outputs are rejected. This execution was
needed to validate the extraction, not to repeat the completed original audit.

## Step 8 corrected lexical mechanism

`lexicon/selection.py` treats exact-vocalized dictionary lookup as retrieval only.
It retains separate entries for identical page words and binds entry, sense and
plural-form references to the complete original entry hash and source snapshot.
POS/root/form/participle conflicts reject or leave uncertainty. Missing evidence
never turns a QuranMorph singleton or first lookup into an accepted identity.

Lexical definitions/plurals require explicit, resolving adjudication records:
selected senses and forms must belong to the accepted entry. Relation-only senses,
foreign/stale references and case/dual artifacts are rejected. There is no fuzzy
English acceptance criterion, cross-entry plural union or QF fallback in an
accepted lexical-definition field. Exact matching is deliberately conservative;
future citation transformations and manual acceptance migration need the evidence
and review workflow specified in the plan, not improvised suffix removal.

All coordinate-bound raw word glosses and tiers remain available, including valid
negative `None`, passive/negated examples and multi-segment words. Heuristic cleaned
glosses remain labeled suggestions, not segment definitions. Legacy manual bytes
are unchanged. Healthy values can appear as **unconfirmed previews**; malformed
commands, terminal-letter anomalies and contaminated English are quarantined from
preview fields while retained in the raw legacy record. Integrity checks run for
unreviewed as well as reviewed values. Legacy Reviewed never grants a new
identity-bound acceptance.

No production acceptance ledger currently exists. Consequently automatic lexical
definitions/plurals abstain; some healthy legacy previews remain visible but are
not certified. Every candidate still needs review. This larger, explicit unresolved
population replaces the earlier false assurance of a narrow Auto-QA queue.

## Step 9 context and ranking mechanism

`context/corrected.py` separates source character spans from coordinate indexing.
No-stop, paired-stop, sakt, rub and sajdah annotations remain in exact source
fragments. Existing ordinary-stop and ayah boundaries and the four explicit
word-coordinate merges remain; no new recitation rule is inferred. A paired-stop
window is conservative and may not be the smallest or a complete semantic unit.
Every context is marked semantically unverified and its English is labeled rough
orthographic-word support. Word glosses remain ordered by coordinate, even when
multiple lexical segments share the same orthographic word.

`context/render.py` highlights the exact target span without rejoining source
fragments or inserting spaces. `vocalized_compare_key` handles initial shadda by
base-letter combining cluster and preserves internal gemination; it affects
ranking only, not source display. Corpus-wide and synthetic span tests validate
synchronization, not audible identity or expert syntactic completeness.

## Remaining boundaries

Audio HTTP/cache/fallback corrections are step 10; the extracted legacy media
adapter deliberately retains known defects. Re-import/update, actual collection
retirements/merges, rank repositioning and mobile visual acceptance remain steps
11–12. There is no automatic production APKG build in this work. Legacy notebooks
remain historical executable implementations until the later CLI cutover; do not
mix old root-level tables with corrected candidate artifacts. Manual-review
migration/resumption remains step 13, with source grants/revocation/off-device
backup still open as recorded previously.

## Verified corrected run

Completed CLI run (no acceptance ledger supplied):

```bash
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli finalize --input-dir "$PWD" --evidence-dir "$PWD/builds/step06-corrected/result" --output-dir "$PWD/builds/new-finalize-output"
```

Final committed-source output: ignored `builds/step789-committed/result/` (runtime code commit `b9e5326`). The earlier `builds/step789-finalized/result/` is retained as comparison evidence. The manifest
tracks upstream/source/code/output hashes. Verification is persisted alongside it
as `verification.json`; run `tools/verify_finalize.py ROOT EVIDENCE_DIR RESULT_DIR`
against trusted local artifacts to repeat those checks without recomputing lexical
retrieval/finalization. Finalization does not modify its upstream tables.

| Verified check | Result |
|---|---:|
| Review candidates | 4,843 |
| Raw all-tier occurrence evidence retained | 75,975 |
| Orthographic context coordinates | 77,429 |
| Exact reconstructed source windows | 10,515 |
| No-stop / paired / sakt / rub / sajdah annotations retained | 68 / 12 / 7 / 199 / 15 |
| New accepted dictionary identities | 0 |
| Original reviewed records retained as unconfirmed evidence | 188 |
| Nonempty healthy legacy-definition previews | 187 |
| Rows with manual integrity/quarantine signals | 28 |
| Candidates remaining NeedsReview | 4,843 |
| Targeted tests | 54 PASS |

The 28 flagged rows include overlapping signals; the field-signal counts are 25
suspicious terminal repetitions, three malformed-Arabic fields, one reserved
command and one Arabic-in-English signal. They are not 28 newly established
linguistic errors. Original values remain retrievable; no letter deletion or
manual approval migration occurred. The audit's previously confirmed defects
remain the established ground truth for that historical sample.

Every selected segment, highlighted orthographic word, raw gloss, context English,
reference, planned audio coordinate and location-tag population was reconciled.
HTML reconstructs exact source fragments after removing only the highlight span.
This proves synchronization with the declared coordinate scheme, **not the spoken
content of the unvalidated recording**. All contexts remain semantically unverified;
source-span preservation does not establish independent syntactic completeness.

SHA256 checks against the private pre-remediation snapshot confirm the old manual
CSV, frozen tables, final lexicon, QF/QuranMorph and Tanzil inputs remain unchanged.
Neither this run nor parity generated a new APKG or touched a user's collection.

The final build followed optional-ledger hardening and canonical candidate-evidence
ordering. Runtime code hashes match committed sources. The scalar candidate CSV
and complete context-map pickle are byte-identical across the two executions;
this comparison does not claim ZIP/APKG determinism. No new semantic or audio
acceptance was introduced by that hardening.
