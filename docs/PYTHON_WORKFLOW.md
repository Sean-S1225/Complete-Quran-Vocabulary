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
