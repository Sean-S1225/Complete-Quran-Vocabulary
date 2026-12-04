# CompleteQuranVocabulary — resumable checkpoint

Updated 2026-12-03 (America/New_York). Branch: `remediation`.

## Current state

- Original audit complete. Locally actionable engineering steps1–12 implemented; User now authorized continuing steps13–15 and a final project-state report; implementation in progress. External acceptance gates remain open. Read docs/STEPS_10_12_RESULTS.md before continuing.
- Tested core commit98f37de pushed; CLI/notebook cutover commitf8bdd13; task12 closed at4086955 and pushed. Inspect Git/upstream to determine final commit/push status.
- **77 tests PASS** in original and fresh isolated pinned lean environment; pip check PASS. Full offline4,843-note experimental package built, validated and resumed without replaying upstream audit. Actual Anki26.9.4 full import twice PASS (expected NFC normalization); initial ranks1–5. No user collection touched.
- All4,843 candidates remain NeedsReview, zero accepted dictionary entries;188 legacy reviewed records preserved, no decision migration. Package contains **no uncertified audio** and is not a validated learning deck or public release.

## Authoritative evidence and documents

- `AUDIT_REPORT.md`: completed 13-section audit, D01–D18, primary-source license research and evidence appendix. `CODEX_AUDIT_HANDOFF.md`: intended design, not authority over observed behavior.
- `REMEDIATION_PLAN.md`: 15-step implementation order, phases0–6, 36 finding/risk entries, M01 Python migration and agent waves, R01–R18 gates.
- `docs/STATE_PROTECTION.md`, `docs/PYTHON_WORKFLOW.md`, `docs/SOURCE_VIABILITY.md`: recovery, stage/cell map, source viability.
- `docs/IDENTITY_POLICY.md`, `docs/LEXICAL_POLICY.md`: adjudicated policies and exact regression expectations. No new production semantic overrides were approved.
- `docs/REMEDIATION_STEP_RESULTS.md`, `docs/STEPS_7_9_RESULTS.md`: detailed implementation evidence, commands, caveats and output locations.

## Original audit completed — do not repeat without an evidence gap

- Cached raw01→03 replay reproduced merged/frozen columns exactly, including CAMeL. Fresh04 repeated byte-identical final CSV: SHA256 `7f11f06c19b87065dac1377c27ab52a287c1fc837f882d3d8afc543a9d06a899`.
- Baseline:128,219 raw QAC segments;77,885 included segments;77,429 orthographic words;6,236 ayahs;4,875 IDs.365 unique stratified rows exported/traced; this is not certification of365 translations.
- All selected coordinates and location-tag sets checked.208 QuranMorph extra-nun anomalies; refined QAC/Tanzil residuals12:39:1 and12:41:1; two ordinary-alef auxiliary exceptions43:2:1 and44:2:1.
- Audio research:35 live verses/494 words; provider paths disagree with formula for223 sampled words;45 URL checks,44 valid HTTP200 MP3 and one provider-path404. Existing100 packaged MP3s decode. No listening-based certification; do not blindly replace formula with provider metadata.
- Faults proved destructive manual reset, wrong dictionary/morphology/plural/definition selection, HTTP200 HTML accepted as MP3, QA bypass/nonexpiring approvals, limited fallback candidates, Unicode ranking issue. Tested fallback did synchronize visible fields within surviving candidates.
- Disposable Anki26.9.4 backend100→4,875→4,875 imports preserved stable GUIDs and review scheduling. Always-update overwrote local fields/tags; if-newer retained newer local edits. Updated ranks did not reposition existing new cards. No user collection touched.
- Primary-source licensing research completed in audit; acquisition grants, audible identity, cross-client rendering and portable installation remain unverified. Reuse links/evidence; revalidate terms before actual new acquisition/distribution decisions.
- `audit_evidence/` retains scripts/logs/samples/manifests. `faults/fake.mp3`, no-audio and synthetic-rank packages are deliberately invalid/test-only; never distribute. Preserve historical `source_manifest.json` and `final_verification.txt` unchanged.
- Important correction: five QF strings `None` are valid negative glosses, not erroneous display.03 default NA parsing lost them; corrected workflow preserves them.

## Protection / steps 1–3

- Private restore-tested snapshot outside Git tree: sibling `CompleteQuranVocabulary-private-backups/2026-11-27-pre-remediation`.696 manifest entries, regular-file hashes verified;278 review rows/188 accepted parsed-equal on restore, both frozen pickles restore/hash verified without executing them. Root0700/files0600; separate current/historical manifests and private baseline IDs/environment/disposition records retained.
- Same-disk snapshot only; no off-device recovery destination established. Git excludes datasets, decisions, media and audit evidence; a push is not their backup.
- D16 source credential externalized before Git publication; notebook outputs removed. Rotation/revocation and prior external exposure remain UNVERIFIED. No credential was used in this work; resolve before authenticated acquisition.
- D01:03 c37 now exclusive-creates `manual_lexeme_review.proposed.csv`, never durable decisions. Review-store prototype has lock/revision conflict checks, history, duplicates and lossless legacy representation. Old review CLIs are not migrated; no production decision migration performed.
- Source viability inventory started, with conditional choices and grant/replacement impacts. Public distribution/storage permissions not silently inferred from accessible URLs; no rightsholder contact made.

## Corpus/evidence / steps 4–6

- Ordinary callable01/03 extraction, cached CLI corpus/evidence, optional frequency report. No notebook execution/exec/network/decision writes in runtime. `builds/` ignored.
- Legacy parity evidence: `builds/step04-parity-recovered/parity-verification.json`:4,875×34 vocabulary and77,885×39 occurrences zero per-column differences; merged dataframe exact. Optional large duplicate CSV export was interrupted after retaining completed tables; that interrupted run is not a complete stage. Exports are now opt-in/streamed.
- Corrected upstream: `builds/step06-corrected/result/manifest.json`.75,975 selected segments,4,843 IDs,75,489 included word coordinates.1,910 exact preposition-governed PRON exclusions;254 aliased occurrences;26 complete retirements and six aliases; all15 numbered homographs retained. Raw128,219 segments remain intact.
- `identity_migration_verified.csv` is authoritative for the retained step06 review map; original provisional summary missed some merge-survivor flags. Current generator fixes those directly. Six survivors need targeted identity/content review; no approvals/history automatically inherited.
- Five `None` glosses restored.186 root differences are pandas nan→empty representation only;4,792 rank changes reflect population plus deterministic frequency/ID ties. Neither alone warrants lexical rereview. `maA`/`laA` need downstream evidence inspection for restored +2/+3 negative glosses.
- Canonical orthographic map preserves raw QuranMorph strings:208 extra-nun anomalies within6,191 total raw-string differences (mostly encoding, not errors). Unknown textual mismatches rejected; named source exceptions explicit.

## Lexical/context / steps 7–9

- Extracted reference stages: `finalize/legacy.py`, `context/legacy.py`, `media/legacy.py`, `anki/legacy.py`. Original16fields, IDs/GUID namespace/templates preserved. Known legacy lexical/media failures remain characterization-only. Full CLI notebook cutover is step12.
- Full reference parity: `builds/step07-parity/result/parity.json`, final4,875×31/context77,429×11 zero value differences. Necessary new extraction validation, not a repeated original audit.
- Astra High adjudicated lexical policy and negative gold expectations; its later test-writing turn hit usage limits. Primary implemented those specified oracles. No speculative translation/citation overrides approved.
- Corrected selection: strict vocalized canonical retrieval; entry/sense/form IDs bind snapshot/content; explicit POS/root/form/participle conflicts; no fuzzy-English, singleton, inflection-route or first-match acceptance. Definitions/plurals require resolving adjudication references. Foreign/stale/relation-only/case/dual references rejected; duplicate/boolean ledger entries fail closed.
- Raw word glosses/tier evidence retained for all occurrences, including multisegment words. Cleaned gloss remains an explicitly heuristic suggestion. Legacy values are preserved; integrity checks/quarantine run regardless Reviewed. Original manual CSV still278 rows/188 reviewed/90 pending, unchanged.
- **Final handoff artifact:** `builds/step789-committed/result/` from runtime code commit`b9e5326`; `manifest.json`, `review_candidates.pkl/.csv`, `context_map.pkl`, `verification.json`. Earlier `builds/step789-finalized/result/` remains comparison evidence. Current runtime code hashes match final artifact; scalar CSV and complete context pickle are byte-identical across the two runs.
- Verification PASS:4,843 lexemes,75,975 all-tier raw occurrence evidence records,77,429 context coordinates,10,515 exact reconstructed source windows. All selected segments/words/glosses/references/planned audio coordinates/location tags synchronized. All audited annotations retained: no-stop68,paired12,sakt7,rub199,sajdah15. HTML preserves source spacing/marks; initial-shadda key uses combining clusters, preserving internal gemination.
- 0 accepted dictionary entries;188 legacy reviewed records retained;187 healthy legacy-definition previews;all4,843 NeedsReview.28 rows have overlapping quarantine signals (25 terminal-repeat field signals,3 malformed-Arabic,1 command,1 Arabic-in-English); these are not28 newly proven errors. All188 need targeted confirmation at step13; no letters/commands auto-corrected or migrated.
- 54 tests PASS and diff checks PASS. Manual CSV, original frozen/final files, QF/QuranMorph/Tanzil inputs match private-baseline SHA256. No availability/listening claim: planned-coordinate synchronization is not proof of the spoken word. Context semantic completeness remains explicitly unverified.

## Steps10–12 completed engineering evidence — 2026-12-03

- docs/MEDIA_ANKI_POLICY.md: Astra High adjudication. Media resolver now preserves all preference tiers, full fallback provenance and coupled context/reference/gloss/audio. Listening ledger binds human/complete-word/boundary/meaning evidence to coordinate+URL+SHA256+parent hashes. No real acceptances supplied. Offline cache/frame/decoder validation cannot certify spoken identity.
- builds/step10-media-inventory/result/:188 existing MP3s valid under structural/frame/full decoder checks, originals untouched. Cache uses immutable full-hash names and locked atomic writes. Frame-aligned truncation without authoritative declared length remains a caveat.
- builds/step11-backend-final/anki-verification.json: actual disposable Anki26.9.4 six-note tests PASS. Stable GUID/note/card identity/revlog/scheduling; backup; coupled local field/tag conflict planner; custom Quran:: tag preserved; new-only reposition skips suspended/filtered/prior-reviewed-reset cards. Identity retire/merge plan never deletes or combines histories. Always-update can overwrite local changes; APKG alone is not safe reconciliation.
- CLI/workflow.py: offline experimental build, immutable parent links, source/runtime-bound resume, no decision writes/network; snapshot-collection and plan-update read-only; package validation release_ready=false.16fields/model/deck/GUID retained. Four active notebooks now read-only artifact clients; old code in Git0dcc303/private backup and characterization modules.
- requirements-runtime.lock installed in builds/step12-clean-venv (no inherited site packages); editable install, pip check and77 tests PASS. Lean CPython3.11/macOS cached runtime only, not full CAMeL/authenticated acquisition or cross-platform/hash-locked install. Logs /tmp/cqv-step12-clean-{install-escalated,editable,pip-check,tests}.log.
- Full build completed from installed CLI, reusing step06-corrected/result and step789-committed/result; no expensive upstream audit replay. builds/step12-full/{state,complete}.json and package/result/review-candidate.apkg,4,843notes/noaudio. Runtime commitf8bdd13; package manifest SHA25606f2b346637a62a5c89a1ccc78348132c786f1443a7aecc4d86cff6f9cd94b37. Validate PASS, --resume PASS; logs /tmp/cqv-step12-{full,package-validate,resume}.log.
- tools/check_full_package.py verifies complete package in disposable actual Anki: builds/step12-native-final/verification.json PASS after two imports, allfields/tags/GUIDs (Anki NFC), initial ranks1–5,SQLiteintegrity,3renderedHTML previews. Initial raw-byte comparison failed only expected Unicode NFC normalization; corrected comparison permits no other changes. Earlier builds/step12-native-acceptance retains failed raw-byte-check experiment; use native-final for final acceptance.
- Inspected isolated Chrome screenshots desktop.png and narrow-520.png in builds/step12-native-final: Arabic/RTL,targethighlight,long-contextwrapping,explicit unresolved/rough-support/audio labels.390px capture clipped by headless viewport behavior; NOT accepted as mobile evidence. Real mobile/accessibility/font/night-mode/playback certification remains open.
- Final77-test run PASS (5.077s);404 existing baseline data/media files hash-identical to private snapshot. git diff --check PASS.
- docs/STEPS_10_12_RESULTS.md consolidates commands, outcomes, update safety and gates. No production manual-review CSV/raw input/media/deck overwritten; generated/private evidence stays ignored. No authenticated source acquisition or real collection migration.

## Exact next work / unresolved gates

1. STOP: user requested finishing12 only. Inspect status/upstream before any later work; do not repeat completed audits/builds without a concrete gap.
2. On a new instruction, step13: fingerprinted conflict-safe QA/review workflow, planned decision migration and targeted confirmation of188 legacy rows. No automatic approvals/history inheritance. All4,843 candidates presently NeedsReview.
3. Human listening/mapping and expert semantic acceptance, source storage/redistribution grants/notices, credential rotation/exposure disposition, off-device backup, full acquisition environment and actual mobile/accessibility acceptance remain UNVERIFIED. Technical test success does not close these gates.

## Steps13–15 in progress — 2026-12-03

- User authorized13–15, coherent commits, and PROJECT_STATE_REPORT.md explaining readiness/next steps. No human confirmations, permissions or listening evidence supplied. Software must not invent those.
- Step13 implementation: review/decisions.py + review/pipeline.py implement v2 field decisions, inherit/replace/suppress, field/evidence expiry, unconditional integrity, explicit attributed proposals, locked CAS and immutable previous-byte history. Lossless278-row legacy archive and ID mapping; no legacy Boolean promotion. CLI review prepare/record; finalize/build --reviews reruns occurrence selection before new media/package. Legacy CSV writers retired at entry points; docs/REVIEW_WORKFLOW.md.
- builds/step13-review/result/: all278 rows preserved,188 legacy confirmations pending,90 old pending;4,843 current IDs and28 quarantine-signal rows,0 human confirmations/acceptances. Complete-card review/public release false. Identity summary derived from hash-bound identity_occurrences.csv; historical identity_migration_verified.csv is a diagnostic, not manifest-bound. Initial required-hash attempt failed safely; no evidence changed.
-81 tests PASS after integrity refinements (3.769s), git diff --check PASS. Next: finish step13 tested commit/push; add readiness/rights/notices inventory and testable gates; one versioned no-acceptance build to prove stable outputs, real Anki import, final report/docs and commits. Full human step13 confirmation and step15 public release remain blocked on external evidence.

- Step13 engineering committed/pushed c9e6537;81 tests PASS,278 legacy rows losslessly staged,188 remain human-pending. No legacy CSV mutation.
- Added distribution.py readiness/rights evidence and source-local notice extraction; package deck description + hash-tracked sidecars, upstream source hashes now retained in finalization.83 tests PASS (4.011s), diff check PASS. Public release remains disabled; no rights newly established. Next one full versioned --reviews build from retained evidence with empty migrated approvals; compare all teaching fields, import twice in disposable Anki, readiness report; final report/docs/commit.
