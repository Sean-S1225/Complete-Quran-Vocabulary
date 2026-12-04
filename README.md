# Complete Qur’an Vocabulary

Python/Jupyter pipeline for building a Qur’anic Arabic vocabulary Anki deck.

Read `AUDIT_REPORT.md` before relying on generated cards. The audit identifies unresolved linguistic, rebuild, audio, and licensing issues. This is not a validated public deck release.

## Pipeline

1. `01_build_corpus.ipynb`: ingest QAC and Quran.Foundation data.
2. `02_frequency_analysis.ipynb`: inspect corpus frequencies.
3. `03_build_vocabulary.ipynb`: build lexical evidence and frozen tables.
4. `04_build_Anki.ipynb`: finalize cards and build an Anki package.

`manual_review.py` and `qa_review.py` manage review decisions. Notebook 03 now writes a separate proposed queue. Legacy notebooks still contain unresolved generation defects; use the isolated Python candidates below for remediation.

Set `QF_CLIENT_ID` and `QF_CLIENT_SECRET` in your environment for authenticated ingestion. Previously embedded credentials must be rotated if exposed.

Datasets, review CSVs, audio, generated decks, the local virtual environment, and audit evidence are excluded from Git. Obtain inputs under their applicable permissions; see the source inventory and licensing findings in the audit. The repository alone is not a complete reproducible input bundle. No blanket redistribution license is asserted for third-party content.

The audit describes the pre-publication snapshot. Notebook output removal and credential externalization were performed afterward to prepare this repository for GitHub.

## Remediation foundation

Work is on `remediation`. See [state protection](docs/STATE_PROTECTION.md),
[Python workflow contracts](docs/PYTHON_WORKFLOW.md) and
[source viability inventory](docs/SOURCE_VIABILITY.md).
Cached 01/03 computation is now extracted into Python. With the existing local
environment and permitted source snapshots:

```bash
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli stages
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli evidence --input-dir "$PWD" --output-dir "$PWD/builds/my-candidate" --profile corrected-v1
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m unittest discover -s tests -v
```

Outputs are isolated under `result/`; an existing output directory is rejected.
The corrected profile uses the adjudicated QAC snapshot, excludes bound pronouns,
keeps explicit aliases/provenance, preserves English `None`, and uses validated
Tanzil orthographic coordinates. Notebook 04 reference stages are now extracted, and corrected offline review
finalization is available. Steps10–12 now provide validated offline media staging, safe-update planning and
an experimental CLI package build. The four notebooks are read-only artifact
clients. All4,843 candidates still need review; the test package omits uncertified
audio. See [steps10–12 evidence and usage](docs/STEPS_10_12_RESULTS.md).
These candidate tables are not a validated deck. See
[implementation evidence](docs/REMEDIATION_STEP_RESULTS.md) and
[identity/migration policy](docs/IDENTITY_POLICY.md).

## Offline review-candidate finalization

```bash
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli finalize --input-dir "$PWD" --evidence-dir "$PWD/builds/my-candidate/result" --output-dir "$PWD/builds/my-review-candidate"
```

This preserves source annotations and all word-level evidence, quarantines
suspicious manual values without editing saved decisions, and requires explicit
entry/sense/plural adjudication instead of automatic dictionary promotion. Without
a supplied evidence-bound acceptance ledger, lexical fields remain unresolved or
marked as unconfirmed legacy previews. All current 4,843 rows still require review.
No audio is downloaded or package imported. Read [steps 7–9 evidence](docs/STEPS_7_9_RESULTS.md)
and [lexical policy](docs/LEXICAL_POLICY.md) before using these artifacts.

## Current readiness and review workflow

See [project state and next steps](PROJECT_STATE_REPORT.md). The experimental
4,843-note package builds and imports, but all candidates remain NeedsReview;
no trusted personal-study deck or public release is certified. Source permission,
human lexical/context/listening review and actual mobile/accessibility gates remain
open. The implemented [versioned review workflow](docs/REVIEW_WORKFLOW.md) preserves
all278 legacy records. Do not use the retired root CSV review writers.
[Distribution/readiness instructions](docs/DISTRIBUTION_READINESS.md) explain the
source notices, explicit rights evidence and blocked-gate report.
