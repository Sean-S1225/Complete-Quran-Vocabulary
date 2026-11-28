# Identity policy v1 — D08, P02 and P10

Date: 2026-11-28. Scope: isolated cached corpus/lexicon candidates in remediation steps 5–6. This is an implementation decision based on retained QAC evidence, not human expert certification, a production review migration, or authorization to modify an Anki collection. Numerical QAC homographs remain distinct.

## Evidence and decision

The original notebook's `STEM` test confuses annotation structure with grammatical independence. The audit's 2,461 prefixed PRON occurrences include both bound pronouns and independent pronouns preceded by conjunction, interrogative or emphatic particles. Removing every prefixed pronoun would be wrong.

Read-only reconciliation of every PRON occurrence against the local raw QAC word segments finds **1,910 bound STEM pronouns**, each preceded in its own orthographic word by `PREFIX|bi+` or `PREFIX|l:P+`. The distinction between `l:P+` (preposition) and `l:EMPH+` (emphasis) is essential. There are 1,391 retained PRON occurrences, including 24 under QAC lemma `<iy~aA`.

Evidence inputs (no new acquisition or notebook execution):

| File | SHA256 |
| --- | --- |
| `quranic-corpus-morphology-0.4.txt` | `a1d12923815341face765083805d2148ed2d9f5cc3f7d6665219d887675d8c46` |
| `QuranTotalMergedDatabase.csv` | `95c311f59a0d5c8811bd3cdf0ffaf3231c29ec4ddff00a590c45f119d916d962` |

Raw QAC coordinates and morphology establish the occurrence partitions below. The decision to consolidate the narrowly enumerated independent variants is a linguistic policy judgment; it does not rely on spelling similarity alone.

## Occurrence inclusion contract

1. Preserve every raw source segment, its original form, morphology, coordinate and old ID in provenance. An exclusion changes the selected vocabulary population, never the raw corpus or displayed source text.
2. Exclude PREFIX and SUFFIX entries as vocabulary entries. Preserve the existing INL exclusion. Keep ordinary lemma-bearing STEM entries, including exact numerical discriminators, and existing DEM/REL lemma groups.
3. For a PRON STEM, inspect the complete ordered segment list at the same `(Surah, Ayah, Word)`. If a preceding segment has exact feature `bi+` or `l:P+` and entry type PREFIX, classify the pronoun occurrence `bound_pronoun_preposition` and exclude it. Do not use a substring test that confuses `l:P+` with `l:EMPH+`, or assume Segment > 1 means bound.
4. For non-bound, lemma-less PRON STEMs, only the raw forms in the table below are approved. Require the listed person/gender/number feature and absence of a same-word SUFFIX or another STEM. All other word segments must be preceding PREFIX entries from the observed allowlist: `w:CONJ+`, `w:CIRC+`, `w:REM+`, `f:REM+`, `f:CONJ+`, `f:RSLT+`, `f:SUP+`, `l:EMPH+`, `A:INTG+`, `ha+`. These prefixes do not make the pronoun bound.
5. `<iy~aA` remains one source-defined lemma group, 24 occurrences. It represents independent object-pronoun forms, despite variation in person/number; do not map it onto nominative pronouns or decompose its internal letters into affixes. Observed accompanying prefixes are `w:CONJ+` and `f:REM+`.
6. Unknown forms, changed morphology signatures, unexpected companion segments, or a new PRON lemma require a diagnostic/error and adjudication. Do not infer an identity by stripping marks, shadda, final vowels, letters or prefixes. This v1 contract certifies the named source snapshot, not arbitrary future QAC versions.

| Retained raw Buckwalter form(s) | Required QAC feature | Canonical ID | Retained count |
| --- | --- | --- | ---: |
| `>anaA`, `>anaA"` | `1S` | `PRON:>anaA` | 68 |
| `>anta` | `2MS` | `PRON:>anta` | 81 |
| `>antum`, `>antumo`, `>antumu` | `2MP` | `PRON:>antumo` | 135 |
| `>antumaA` | `2D` | `PRON:>antumaA` | 1 |
| `hiYa` | `3FS` | `PRON:hiYa` | 63 |
| `hiyaho` | `3FS` | `PRON:hiyaho` | 1 |
| `hum`, `humo`, `humu` | `3MP` | `PRON:humo` | 442 |
| `humaA` | `3D` | `PRON:humaA` | 2 |
| `hun~a` | `3FP` | `PRON:hun~a` | 7 |
| `huwa` | `3MS` | `PRON:huwa` | 481 |
| `naHonu`, `n~aHonu` | `1P` | `PRON:naHonu` | 86 |

The exact six aliases are `PRON:>anaA"` → `PRON:>anaA`; `PRON:>antum` and `PRON:>antumu` → `PRON:>antumo`; `PRON:hum` and `PRON:humu` → `PRON:humo`; `PRON:n~aHonu` → `PRON:naHonu`. Existing survivor IDs minimize gratuitous GUID changes. Apply aliases only after occurrence inclusion is decided.

The first three families differ in an orthographic recitation mark or final mark/vowel realization without a person/gender/number change. The final pair differs by initial assimilation marking on the same first-person plural independent pronoun. These are explicit family judgments, not general-purpose Arabic normalization rules.

Keep `PRON:hiyaho` at 101:10:4:1 separate for now. Its final letters require a dedicated citation-form decision; no additional merge is necessary to fix the established bound-pronoun and enumerated variant defects. DEM/REL variants, shared fronts, distinct QAC lemmas and numbered homographs are outside this consolidation.

## Regression evidence and expected deltas

| Fixture | Expected result |
| --- | --- |
| 3:37:21:2 `ki`, preceded by `l:P+` | Exclude bound pronoun; never teach the preposition as its headword. |
| 34:9:15:2 `himu`, preceded by `bi+` | Exclude bound pronoun. |
| 2:160:9:2 `>anaA` / 2:258:21:1 `>anaA"` | Same `1S` identity, retain both raw forms. |
| 2:83:28:2 `>antum` / 2:22:22:2 `>antumo` / 3:139:5:2 `>antumu` | Same `2MP` identity; retain conjunction/circumstantial prefixes. |
| 2:8:10:1 `hum` / 2:4:11:1 `humo` / 2:5:7:1 `humu` | Same independent `3MP` identity. |
| 9:40:13:1 `humaA`, 46:17:14:2 `humaA` | Both independent, retained. |
| 4:176:29:3 `humaA` with `f:RSLT+`, `l:P+` | Bound occurrence excluded despite shared raw ID. |
| 2:11:10:1 `naHonu` / 6:151:19:1 `n~aHonu` | Same `1P` identity; retain original source text. |
| 1:5:1:1 `<iy~aAka` and 1:5:3:2 `<iy~aAka` | Retain QAC lemma `<iy~aA`, including conjunction-prefixed occurrence. |

Five raw IDs contain both populations and therefore cannot be handled by ID-only deletion:

| Old ID | Excluded bound occurrences | Retained independent occurrences |
| --- | ---: | ---: |
| `PRON:hum` | 80 | 68 |
| `PRON:humo` | 293 | 292 |
| `PRON:humu` | 50 | 82 |
| `PRON:humaA` | 10 | 2 |
| `PRON:hun~a` | 17 | 7 |

The 26 wholly retired IDs are: `PRON:Y`, `PRON:Y^`, `PRON:Ya`, `PRON:haA`, `PRON:haA^`, `PRON:hi`, `PRON:hi.`, `PRON:hi.^`, `PRON:him`, `PRON:himaA`, `PRON:himo`, `PRON:himu`, `PRON:hin~a`, `PRON:hu`, `PRON:hu,`, `PRON:hu,^`, `PRON:humaA^`, `PRON:ka`, `PRON:ki`, `PRON:kum`, `PRON:kumaA`, `PRON:kumaA^`, `PRON:kumo`, `PRON:kumu`, `PRON:naA`, `PRON:naA^`. Every occurrence of these IDs in this snapshot has one of the specified prepositional governors. They are tombstones, not aliases to independent personal pronouns.

Expected isolated result: **77,885 → 75,975 included segments; 4,875 → 4,843 IDs**, comprising 26 complete retirements and six alias removals. Filtering alone yields 4,849 IDs. The complete raw corpus remains 128,219 segments; 52,244 are excluded from this vocabulary population. Retained vocabulary segments cover 75,489 distinct orthographic coordinates; this is not the count of all Qur'anic words.

Preserve these 15 numerical IDs exactly: `<i*aA2`, ``>aHoSaY`2``, ``>awofaY`2``, `EaAd2`, `EaSaA2`, `EaSof2`, `Hayov2`, ``Sa`liH2``, `baEol2`, `huwd2`, ``ja`hiliy~ap2``, `jawaAb2`, `maE2`, ``ma`lik2``, `yugaAvu2`.

## P02 aggregation contract

Count one selected lexical segment per occurrence. Derive the denominator from the included population and label it “included vocabulary segments”; it is not comprehension coverage or coverage of all affixes/orthographic words. Sum all lexeme frequencies to this denominator. Compute all Surah/Juz/Hizb/Rub sets from the retained occurrences.

Sort by descending frequency, then exact canonical ID using declared Unicode code-point lexical order; assign unique ranks 1..N. Observed forms/evidence arrays need declared deterministic order too (coordinate order or a specified lexical order), never incoming dataframe order. Shuffling input must preserve semantic output and ranks.

Require at most one nonmissing root and one nonmissing derived form per source identity, and report missing/partial evidence rather than hiding it. Participle status must agree throughout a group; a participle group must not mix Active and Passive classifications. A proposed synthetic group mixing participle/nonparticiple, conflicting roots or incompatible derived forms must fail, not silently take the first value.

**Verb voice differs from participle identity:** an ordinary verb lemma can legitimately contain active and passive inflections. QAC generally leaves active verb voice implicit while explicitly tagging PASS; `qaAla` and `kataba` contain both. Preserve occurrence voice and aggregate the set; never reject or split a verb merely because active and passive forms coexist. A check of nonmissing `Voice` alone would miss this distinction. Number, gender, person, case and tense normally vary within source lemma groups and are not blanket split criteria.

Preserve existing deliberate multi-POS source groups. A baseline per-ID POS-set manifest is an acceptable mechanical allowlist; unexpected expansion raises a diagnostic. Do not enforce a one-POS constraint or invent new splits for N/ADJ, function-word or DEM/REL overlaps. The pronoun aliases above require exactly PRON and the fixed feature signature in their table.

## P10 migration design and approval boundary

Emit an immutable per-occurrence old/new mapping and an ID summary with policy version, input hashes, old/new counts, disposition (`unchanged`, `population_changed`, `alias`, `retired`) and reasons. Preserve old IDs and aliases permanently. A mixed old ID needs separate retained and excluded occurrence records; a one-row old→new table alone loses this distinction.

All four merge survivors require content/evidence review even when their ID spelling already exists. The additional survivors `PRON:humaA` and `PRON:hun~a` have changed populations and also require targeted review. Keep every old manual decision/history. Never select one predecessor's overrides or approvals automatically, never concatenate competing decisions, and never certify a legacy approval solely because its ID survived. Unrelated unchanged decisions remain recoverable and are evaluated under the plan's field-specific fingerprint policy.

Do not delete existing studied notes, copy one review history to multiple meanings, or silently combine the scheduling histories of duplicate notes. Retired and alias notes require an explicit, reversible collection migration plan and human adjudication of history/scheduling; an APKG import does not retire them automatically. Preserve deck ID 2059400110, model ID 1607392319, GUID namespace and 16-field order for unchanged identities. Actual split/merge/retirement migration and real-Anki tests remain step 11/Phase 4 work.

Approved now: implement the explicit inclusion predicate, six aliases, retained provenance and isolated mapping/aggregation tests described here. Not approved by this document: production decision rewriting, collection changes, new linguistic merges, expert certification or release. `hiyaho` citation treatment, broader lemma/sense distinctions, and final review/scheduling adjudications remain explicit follow-ups.
