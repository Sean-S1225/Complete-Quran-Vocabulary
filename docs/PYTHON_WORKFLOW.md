# M01-A/B structured workflow contracts

Zero-based notebook JSON cell indices below remain historical evidence references. These are implementation boundaries, not claims of computational extraction. Step 4 begins extraction. Markdown cells have no computational effect.

| Notebook/cells | Target module | Side effects / constraints |
|---|---|---|
| 01 c0–2 | config / sources | imports, environment credentials, conversion table |
| 01 c3–6 | corpus | raw read, morphology, inclusion/ID policy (D08 unresolved) |
| 01 c7–8 | sources/qf | authenticated network and accumulated response data |
| 01 c9–13 | corpus / artifacts | coordinate joins, CSV/parquet writes |
| 02 c0–10 | reports | cached reads, plots, historical denominator; optional |
| 03 c1–13 | corpus / lexicon/evidence | reads, aggregation, tiers, English cleanup |
| 03 c15 | sources/quranmorph | auxiliary CSV read/evidence |
| 03 c17–29 | lexicon/candidates | normalization, Kaikki read/index/query/matching; D02/D03 |
| 03 c31–35 | lexicon/diagnostics | prints, CAMeL local database load |
| 03 c37 | artifacts / review/queue | frozen exports; exclusive proposed queue only |
| 04 c0 | environment | pip magic; remove on extraction |
| 04 c1–5 | sources / context / review | pickle, decisions, QuranMorph/Tanzil/QF reads |
| 04 c6–13 | lexicon / review/qa | headword, senses, plural, QA; known defects |
| 04 c14–18 | context | Unicode/ranking/selected examples/location tags |
| 04 c19–22 | artifacts | CSV export and diagnostics |
| 04 c23 | media | HTTP session/cache/download writes |
| 04 c24–26 | anki / media | model/schema/templates/resolver/package writes |
| 04 c27–28 | cli / reports | top100 invocation and inspection |
| manual_review.py / qa_review.py | review | legacy decision writers; not migrated yet |

## Accepted v1 boundaries

`src/quran_vocab/contracts.py` declares logical inputs/outputs and network flags. Acquisition is explicit and separate from cached corpus/evidence/finalization. Media resolution emits realized examples; packaging must consume them offline. Build stages never write durable decisions. Source coordinates and lexeme IDs remain distinct, and no identity change is part of this skeleton.

Every eventual manifest must carry source/config/code/schema hashes, decision revision and realized provenance. `artifacts.stage_output` currently establishes isolated, non-overwriting publication only; full P11 manifests/resume are later work. Config must use explicit paths/environment secrets; no working-directory-dependent computational paths will be accepted on extraction. The existing notebooks still have those legacy paths.

Deck 2059400110; model 1607392319; GUID namespace `CompleteQuranVocabulary` plus raw Vocabulary ID. Preserve all 16 fields in audit §8 until a tested migration explicitly changes them. No schema/ID migration is implemented here.

## Queue and review prototype

03 c37 now writes `manual_lexeme_review.proposed.csv` with exclusive create, never the durable manual CSV. Existing proposals cause a clear file-exists failure; use an isolated build directory. New IDs are not automatically approved or merged. Existing/retired decisions remain untouched. Old notebook versions in backups remain destructive and must not be run against working files.

`review.store` prototypes lock/revision checking, duplicate rejection, prior-byte history and a lossless legacy representation. Blank overrides remain inherit; suppress is not inferred. Approval provenance is explicitly unfingerprinted. This prototype is not wired into legacy review tools, which remain single-reviewer only until their migration. No production decisions were migrated.

## Run/check

```bash
PYTHONPATH="$PWD/src" python3 -m quran_vocab.cli stages
PYTHONPATH="$PWD/src" python3 -m unittest discover -s tests -v
```

Only stage inspection is executable in the CLI. Corpus/build/acquire commands are intentionally absent until extraction. Imports have no corpus/network/write effects. A complete dependency lock/runtime parity test remains later work; the skeleton uses only the standard library. No claim is made that the notebooks have been converted already.

## Steps 4–6 update — cached computation available

The earlier foundation section describes the step 2 baseline. `corpus` and
`evidence` CLI commands are now implemented, consuming explicit local source
snapshots and publishing a new isolated `result/` directory with hashes/manifests.
`corrected-v1` is the default; `legacy-parity` is an explicit diagnostic mode that
retains known historical data choices. No network or manual decision writes occur.

```bash
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli corpus --input-dir "$PWD" --output-dir "$PWD/builds/corpus-candidate"
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli evidence --input-dir "$PWD" --output-dir "$PWD/builds/evidence-candidate"
PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -m quran_vocab.cli report frequency --occurrences "$PWD/QuranTotalMergedDatabase.csv" --output-dir "$PWD/builds/frequency-report"
```

After local installation from `pyproject.toml`, `quran-vocab` is the equivalent
entry point. Runtime dependencies are declared; the full pinned environment is
still P15 work. `evidence` defaults to installed CAMeL analysis; install the
`morphology` extra and its permitted resource separately. `--without-camel` is
explicit diagnostic mode and cannot claim full frozen parity. `--csv-exports`
streams optional large nested CSV copies; pickles and manifests are the normal
internal outputs. Only load these locally generated/trusted pickles.

`corpus/build.py` extracts 01 c3–6/9–11, `corpus/morphology.py` extracts 01 c2/4,
`lexicon/evidence.py` extracts 03 computational cells without writers, and
`reports/frequency.py` replaces optional02 counting/coverage. `corpus/orthography.py`
uses only 04 c4's coordinate-token functions to reconcile source spellings; it
is not the future learner-facing context module, and does not claim D11 is fixed.
Raw source token strings and all discrepancies are retained separately.

The corrected candidate is deliberately not copied over production frozen tables
or handed to old 04 automatically. Those integration, linguistic and package
corrections remain steps 7–12. Manual decisions and studied notes are preserved.

## Steps 7–9 update — offline finalization and source display

`finalize/legacy.py`, `context/legacy.py`, `media/legacy.py` and `anki/legacy.py`
provide the parity-verified 04 reference boundaries. Their legacy selection and
media defects are intentionally characterized; they are not production release
commands. Media/session/model/package creation is explicit and lazy.

`finalize/pipeline.py` consumes hash-verified step06 corrected artifacts and explicit
local source paths; `finalize/corrected.py` combines `lexicon/selection.py` and
`context/corrected.py` into an isolated review-candidate stage. `context/render.py`
highlights exact source spans without rejoining source text. No network, CSV
decision writer, package invocation or collection operation occurs. CLI examples
and verified scope are in `STEPS_7_9_RESULTS.md`.

Optional `--acceptances FILE` is an explicit evidence-bound ledger interface with
policy_version and a decisions object keyed by Vocabulary ID. Each dictionary
record binds the same Vocabulary ID, snapshot/content hashes, entry/citation,
selected sense/form IDs, morphology signature, adjudicator and evidence references.
There are no production records yet. A bare accepted=True or legacy Reviewed flag
is insufficient; manual acceptance migration/UI remains step13.

The thin-notebook cutover remains step12. Do not run legacy notebooks as an
alternative corrected production build, and do not feed unverified review
previews to a release package.

## Steps10–12 cutover completed

The four active notebooks are read-only clients. Use the installed `quran-vocab`
CLI for explicit offline builds and validation. Legacy adapters are characterization
references only. See [results and commands](STEPS_10_12_RESULTS.md) for the pinned
lean environment, resumability, package safeguards and still-open acceptance gates.
Step13 decision migration has not started. Earlier future-tense statements above
describe historical stage boundaries, not the current execution entry point.

## Steps13–15 review and distribution integration

`review prepare`, `review record`, `finalize --reviews` and `build --reviews`
provide versioned evidence-bound field decisions and lossless legacy staging.
`readiness` checks exact artifact links and reports unresolved gates. Details:
[review workflow](REVIEW_WORKFLOW.md), [distribution/readiness](DISTRIBUTION_READINESS.md)
and the root PROJECT_STATE_REPORT.md. An explicit working store is separate from
immutable queue artifacts; builds never write decisions. The public release path
remains disabled. Earlier statements that step13 is not started are historical.
