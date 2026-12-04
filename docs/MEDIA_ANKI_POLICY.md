# Media and Anki policy v1 — remediation steps 10–12

Date: 2026-12-03. Applies to offline cached candidates, isolated media staging, disposable Anki acceptance tests and review-package preparation. It does not authorize new recording acquisition, certify audible identity, establish content rights, approve lexical fields, or modify a user's collection. Read `IDENTITY_POLICY.md`, `LEXICAL_POLICY.md` and `SOURCE_VIABILITY.md` alongside this contract.

## Retained evidence and scope

The audit compared 494 word records in 35 verses: provider paths differed from coordinate-derived paths for 223 words. Examples include the explicit merged-word verses 2:181 and 13:37. One sampled provider path returned 404; valid HTTP responses and stable cached metadata therefore cannot select the authoritative numbering scheme. The original 100 packaged files decoded, but no retained human listening evidence establishes their spoken identities. Do not repeat live probes or replace one scheme wholesale with the other.

The old downloader accepted HTTP200 HTML and wrote directly to its final cache path. Its name identified lexeme/reference/path rather than recording bytes. Old occurrence ranking discarded lower-preference examples before media resolution. These behaviors must remain confined to the explicitly named legacy characterization adapter.

Retained Anki26.9.4 experiments establish unchanged-GUID import stability and preserved review scheduling, not successful identity migration. They also show that always-update can replace local fields/tags, if-newer can retain stale content, and changed FrequencyRank did not reposition existing new cards. Current corrected candidates are all NeedsReview; no lexical/audio readiness claim follows from building a complete package.

## Independent media statuses

Keep these dimensions separate in every record:

| Dimension | States and meaning |
| --- | --- |
| Availability | `cached`, `missing`, `unreadable`; no HTTP inference in offline mode. |
| Byte validation | `valid`, `invalid`, `unverified`; describes actual bytes and decoder checks only. |
| Audible identity | `verified`, `mismatch`, `uncertain`, `UNCERTIFIED`; requires listening evidence tied to those bytes and the intended orthographic target. |
| Mapping | `adjudicated`, `conflict`, `unverified`; records source coordinate/recording numbering relation. |
| Rights | separately recorded scope and evidence reference; unresolved rights are not cured by valid media or successful playback. |

Default operation is offline and performs **no network requests**. It may inspect existing local media and stage a validated copy into an explicit isolated output directory. It may generate a clearly marked review package with audio omitted. It must not silently include UNCERTIFIED, uncertain or mismatched audio. Strict `audio_required` mode fails if any required note lacks an eligible asset; `review_no_audio` mode deliberately emits an empty Audio field and manifest reason. Neither mode may downgrade itself to the other on failure.

The present default with no listening ledger is UNCERTIFIED, even for the historically decoded 100 files. No source grants or existing permissions are asserted by this document. Audio incorporation must also respect an explicit, evidence-backed usage scope; no bundled recording or network acquisition is needed to exercise the implementation with synthetic fixtures or create a no-audio review candidate.

## Offline byte validation and content-addressed staging

Required validator input: explicit allowed local root, regular-file path, expected full SHA256 when supplied, optional known source length/hash, and a declared validator/version. Output: byte count, full SHA256, detected format/codec, decoded duration/sample count where available, channel/sample-rate metadata, decoder/version, result and machine-readable reasons.

Reject an empty file, HTML/text masquerading as audio, unsupported or malformed encoding, decode errors, nonfinite/nonpositive duration, hash/known-length mismatch, path traversal, or an unexpected symlink outside the allowed root. Filename extension, Content-Type, HTTP status, header signature, and metadata parsing alone are insufficient. Decode the complete stream using the supported pinned decoder, check its exit/error output and validate plausible stream metadata. A validator unavailable at runtime yields unverified/failure, never valid by fallback.

A clean decode still cannot prove that a syntactically valid file ends at the correct spoken-word boundary. Record completeness limitations unless a trusted original hash/length or listening observation establishes them. Do not claim “authentic complete word” from duration alone or impose an arbitrary one-size duration threshold that rejects legitimate long words without evidence.

Name staged assets by full byte content identity, for example `qv_audio_<sha256>.mp3`. The same bytes may be physically deduplicated across URLs, but each target/URL/mapping retains its own manifest record. Changed bytes at the same URL get a new filename and invalidate the old listening evidence. A previously existing destination must match the expected hash exactly; mismatched bytes are a collision/corruption error, never silently reused or overwritten.

Copy/write to a unique temporary file in the output filesystem; validate/hash the staged bytes; flush and atomically finalize only after all checks pass. Record interruption cleanup and never expose a partial final filename. A build must not mutate source media or delete a user's cache. Invalid inputs may be excluded with a quarantine inventory; moving them is allowed only inside the build's own staging area. Recheck byte identity before packaging to catch changes after validation. The package manifest binds the exact staged byte hashes.

No new-download implementation is required for this scope. If an acquisition adapter is later enabled, authorization/terms, trusted origin, bounded timeout/retries, maximum byte size and atomic validation are separate mandatory inputs; it cannot be reached implicitly from text selection, cache miss, import, or package creation.

## Listening and coordinate gold-set ledger

Use versioned structured records, not a bare `verified=True` column. A minimum listening record contains:

* Record ID, schema/policy version, reviewer identity, review timestamp and evidence/note reference; method explicitly `human_listening`. Synthetic test records must be visibly fixture-only and excluded from production ledgers.
* Intended `(Surah, Ayah, Word)` and exact orthographic target text, the text-source snapshot/hash and coordinate convention/version; related lexical segment/ID is retained separately. The audio unit is the complete written word, which may contain several vocabulary segments.
* Recording source/reciter/version if known, exact source path or URI as acquired, local byte SHA256 and byte count, decoder-validation reference, and the competing formula/provider paths when they disagree. Unknown reciter/version remains explicit rather than invented.
* What was heard, whether the target is complete and correctly delimited, outcome `verified` / `mismatch` / `uncertain`, and explanation of any mismatch, extra context, missing beginning/end, or unresolved numbering relation.
* Explicit scope: the exact recording bytes and coordinate reviewed. Any proposed wider numbering rule has its own separately adjudicated rule ID, covered ranges and exceptions; a small sample is not a certification of every file.

Validate required fields, hashes, supported method/version and coordinate/text agreement. Reject stale hashes, conflicting duplicate decisions, unknown coordinate conventions or a purported verification without attributed listening evidence. Model agreement, an ASR transcript, coordinate-shaped filenames, QF metadata agreement, or successful decoding cannot substitute for a human listening result. An ASR output may be retained as auxiliary evidence only.

Prepare the gold queue from retained evidence: both formula/provider disagreements and agreements; common and rare words; prefixed/suffixed and multi-segment words; basmala handling; explicit word merges at 2:181, 8:6, 13:37 and 37:130; pause edges; primary and fallback examples. Include positive and negative/uncertain outcomes. No human results are fabricated for these cases. Unresolved mapping conflicts block that recording's eligibility even if another sampled verse was verified.

Every packaged recording needs an applicable nonconflicting identity/mapping decision for its exact bytes and target. A valid sample only certifies the sample's scope. A future formally reviewed numbering rule can support its declared scope, but does not make byte changes or unexplained exceptions automatically verified.

## Complete preference ordering and realized examples

Build a deterministic, offline ordered list containing **all eligible identity occurrences** for each lexeme. Lexical/accepted-sense suitability, valid coordinates, valid source text and the same lexeme identity are hard constraints; suffix absence, citation similarity, whole-word equality, single-segment simplicity, singularity, context length and availability metadata are preferences. A less-preferred form must remain reachable. Do not reuse the legacy `restrict_if_possible` chain to create the resolver's candidate pool.

Preserve the existing declared preference sequence as a lexicographic key where appropriate, ending with `(Surah, Ayah, Word, Segment)` for deterministic ties. A planned selection, when retained for traceability, must be identified by its explicit coordinate rather than by assuming `ranked.iloc[0]`; skip only that actual already-tried identity. Source-level deduplication cannot erase different target mappings to the same file or suppress a better-supported mapping.

The resolver tries candidates in order subject to a declared finite attempt budget. Record every rejection/failure and distinguish `all_candidates_exhausted` from `attempt_budget_exhausted`. Missing/invalid/UNCERTIFIED assets are not successes. Availability or shortness cannot override unknown or conflicting lexical sense. For a review-only candidate, a changed example may be retained as unconfirmed text, with audio omitted and NeedsReview preserved; it is not an accepted learning fallback.

Each success returns one immutable **realized occurrence record**, created from the validated source row, not piecemeal updates to the prior example. Recompute together: lexical segment and segment coordinate; complete orthographic word; exact context-before/target/after and source offsets; raw target word gloss and rough English context; reference; media path/URL, byte hash, content filename and listening/mapping status. Preserve annotations and whitespace through the established context renderer. Lexeme-wide Surah/Juz/Hizb/Rub tags and frequency remain derived from all included occurrences, not the realized example alone.

The package and final scalar CSV must be generated from this same realized record. Keep the planned choice separately for provenance. No stale planned Arabic/English/reference may survive a fallback. A choice change reopens example/context/audio approval dependencies; it does not automatically reopen an unchanged lexical definition. Existing accepted sense evidence must still cover the new occurrence.

Minimum per-note realized manifest: build ID; Vocabulary ID and GUID; source/input/code/environment/manual/adjudication hashes; ranking policy and ordered candidate digest/count; planned coordinate; attempted coordinates/status/reasons; realized coordinate or explicit no-audio choice; lexical and orthographic forms; source offsets/text/context digests; field payload hash; source path and recording identity; staged media filename/full hash/validation/listening references; fallback reason; unchanged lexeme-wide tags; NeedsReview and missing gates. Build summary declares full/subset ID scope, expected/actual counts, audio mode, missing/invalid/UNCERTIFIED totals, `release_ready=false` until external gates pass, and hashes of every packaged artifact.

## Stable Anki schema and field semantics

Preserve deck ID **2059400110**, model ID **1607392319**, GUID computation `genanki.guid_for("CompleteQuranVocabulary", raw_vocabulary_id)`, and this exact field order:

`VocabularyID`, `Headword`, `Plural`, `Definition`, `Root`, `POS`, `Frequency`, `FrequencyRank`, `QuranicForm`, `OccurrenceGloss`, `ExampleReference`, `Audio`, `ObservedForms`, `HeadwordSource`, `DefinitionSource`, `NeedsReview`.

GUID input is the raw canonical registry ID, never HTML-escaped field text or row index. Keep model/card-template ordinals stable. Template labels/CSS and sidecar provenance may improve without reordering or appending fields. Internal `QuranicForm` contains rendered context and `OccurrenceGloss` contains rough context support; learner labels must make these semantics explicit. Audio, when eligible, is the highlighted orthographic word, not necessarily the citation headword or the entire displayed passage.

No-audio review packages use the same semantic identity contract, are unmistakably labeled as review candidates, and target **disposable profiles/collections** during validation. Their stable IDs would update an existing deck if imported, so they are not a safe automatic update to a user's study collection. Do not strip NeedsReview or portray source-citation/manual-preview text as accepted because a note exports successfully.

Compare the extracted package's complete GUID/field/tag/media inventory with the realized manifest and expected ID set. Compare semantic payloads rather than ZIP timestamps. Guard missing, duplicate and foreign IDs, escaped-vs-raw ID mismatches, model/field-order drift, dangling sound references, extra media and media hash mismatch. Require all declared build inputs/code to remain unchanged through completion; publish the completed output marker only after verification.

## Identity migration preserves history

Use the immutable old→new registry and occurrence partition, not Arabic fronts. Current candidate migration has 26 complete retirements, six aliases and six affected surviving IDs. All predecessor decisions/history remain recoverable, and a survivor's existing spelling does not imply unchanged content.

| Transition | Conservative supported behavior |
| --- | --- |
| Unchanged identity | Preserve GUID and all card/review history. Apply only explicitly permitted field/tag updates after conflict review. |
| One-to-one rename | Require explicit registry/adjudication; default plan retains old note and creates a fresh successor. Re-keying an existing note requires a separate tested migration, not guessed import matching. |
| Merge into an existing survivor | Preserve the survivor's history and every predecessor's distinct history. Do not concatenate, transfer or select a predecessor's schedule automatically. Alias notes remain retained pending explicit archival adjudication. |
| Split | Preserve original note/history; successors start as new notes unless a separately adjudicated one-to-one history continuation is proved. Never duplicate one history onto multiple meanings. |
| Retirement | Retain original note/card/revlog. No deletion from omission in a new package or by cleanup. |

An archival proposal may suspend/move an obsolete note's cards to a clearly labeled archive while retaining all fields, tags, GUID, card IDs and revlogs, but **requires explicit migration adjudication**, a private restore-tested collection snapshot, exact before/after plan and conflict checks. Record prior deck, queue/suspension state and all reversible changes. An archival proposal is not authorization to archive; ordinary package import does not implement retirement. Defaults produce plans only and leave the user's collection untouched.

Disposable tests must include studied predecessors, survivor and successors, pending local edits and custom tags. Verify revlog rows and learning/review scheduler values before/after, not merely note count. A real backend dry-run test is not permission to mutate the production collection.

## Local edits, tags and new-card ordering

Prefer an explicit three-way update plan using last generated/imported values, current collection values and new generated values. If current equals prior generated content, an intended generated update can be proposed. If current differs, retain the local edit and report a conflict unless an explicit per-field resolution is supplied. Missing prior baseline means unknown/conflict, not permission to overwrite. Updating `mod` timestamps or choosing always-update/if-newer is not conflict resolution.

Generated location and NeedsReview tags are tracked as exact sets in the previous manifest. Preserve unrelated user tags; remove obsolete generated tags only with baseline evidence and the approved update plan. Do not treat every tag under a broad prefix as disposable. Ambiguous ownership/collisions require review. Test both local tag survival and intended stale-generated-tag removal, without promising native APKG import merges tags automatically.

Initial new cards receive explicit deterministic positions from frequency rank/ID. Existing new cards require a separate supported backend reposition operation; rebuilding APKG due values alone is insufficient. Restrict automatic eligibility to never-studied, unsuspended/unburied, nonfiltered new cards (normally `type=0`, `queue=0`, `reps=0`, no revlog, original-deck override absent), and verify the actual backend semantics/version. Learning, relearning, review, suspended, buried and filtered cards keep their scheduler/history state.

Snapshot the exact eligible card set and positions, calculate deterministic target order, apply atomically through the supported backend API and verify the actual new-card queue under the tested deck configuration. Do not silently alter unrelated deck settings to force a passing queue test. Custom new-card ordering or an unknown baseline is a user conflict; defaults emit a proposed plan. Reposition only the approved deck/note scope and record skipped classes/reasons. Rank-only change does not invalidate lexical acceptance.

## Acceptance checks and remaining gates

Engineering checks: offline cache hit/miss; HTML/empty/truncated/decoder-failure rejection; same URL/new bytes; destination collision; interrupted staging; bytes changed after validation; missing/stale/conflicting listening records; provider/formula disagreement; primary and preferred-tier failures reaching a lower preference; all unavailable versus attempt budget; synchronized realized fields; package field/tag/media inventory; unchanged/rename/split/merge/retirement preservation; local edits/tags; explicit new-only queue order with reviewed/learning history untouched.

Trust checks occur **before** loading a locally generated pickle: resolve a trusted configured build root, verify expected manifest/schema/provenance and payload hash, reject mismatches, then deserialize. A hash from an untrusted manifest beside an untrusted pickle does not establish trust. Keep safe metadata/artifact inspections independent of unsafe loading. Pin the supported Python/packages, decoder and Anki backend; report clean-install checks separately from the existing-machine tests. A candidate can be reproducible yet semantically unaccepted.

Render checks must show source citation versus accepted headword, unresolved/legacy fields, dictionary supplement plural, rough English support, word-only audio and review status clearly; inspect RTL combining marks, long contexts, light/dark rendering and keyboard playback where available. Automated HTML checks and a desktop screenshot do not certify Android/iOS or screen-reader behavior.

Human listening/mapping adjudication, expert lexical/context acceptance, production collection migration/conflict decisions, supported mobile/accessibility checks, historical source grants/recording permissions, notice sufficiency and off-device recovery remain OPEN unless actual evidence is supplied. Steps 10–12 may finish their locally testable engineering work and an isolated no-audio full candidate while these gates remain explicit; they must not be reported as a fully accepted learning/release deck.
