# Audit complete — remediation through step 9

Audit date: 2026-11-06 (America/New_York).

Current status (2026-12-02): steps 1–9 locally implemented on `remediation`; corrected candidate synchronization verified and 54 targeted tests pass. All 4,843 rows remain review-required; zero new dictionary acceptances, 188 legacy records retained as unconfirmed previews. Step 10 is next. External grants/revocation/off-device backup remain open. Early audit sections describe the original snapshot; latest implementation evidence is at the end.

## Deliverable and status
- Completed consolidated `AUDIT_REPORT.md`: all 13 requested sections, 18 reproducible defect entries, decision matrix, readiness verdict, licensing register, evidence appendix.
- Verdict: FAIL for trusted unattended learning and public release; PASS WITH CAVEAT for offline snapshot reproducibility.
- Production files were not edited. SHA256 verification against `audit_evidence/source_manifest.json` found zero changes; see `final_verification.txt`.
- No further investigation is required to finish this audit pass. Corrections remain recommendations, not authorized implementation work.

## Completed evidence (do not rerun without reason)
- Repository reconstruction: active notebooks 01→03→04; 02 descriptive; older copy/empty test/exploratory converter identified. No Git metadata/lockfile.
- Offline raw QAC + cached QF replay exactly reproduced merged data. Complete 03 replay matched every frozen column, including CAMeL evidence. Isolated review queue reset proved destructive overwrite.
- Fresh 04 executed twice; final CSV byte-identical. 4,875 IDs, 77,885 included segments, 77,429 orthographic words, 6,236 ayahs. All selected coordinates and tag sets checked.
- 365 unique stratified rows exported; candidate meanings traced for concrete wrong headwords/plurals/definitions. This does not mean 365 independently certified translations.
- Per-word source comparisons: 208 QuranMorph words append literal نَن; three selected exported forms affected, while current Tanzil package targets avoid those extra letters. Refined QAC/Tanzil comparison leaves two source spelling residuals at 12:39:1 and 12:41:1.
- Audio: 35 live verses/494 words matched cached metadata; provider paths disagree with coordinate formula for 223 sampled words. 45 URL checks: 44 HTTP200 MP3, one provider-path 404. Existing 100 MP3s parse. No listening-based certification.
- Fault tests: HTTP200 HTML accepted as MP3; fallback synchronizes context/English/reference but excludes lower-preference occurrences. Reviewed blanks bypass QA. Accept-as-is and duplicate rejection tested.
- Disposable Anki 26.9.4 backend: 100→4,875→4,875 notes, stable GUIDs and review scheduling. Always-update overwrites local fields/tags; if-newer retains newer local edits. Initial sampled queue follows rank; changing ranks does not reposition existing new cards (all due=0).
- Primary-source research completed: Tanzil license/pause docs; QAC download/GPL/FAQ; QF developer terms/audio docs; Quran.com terms; official QuranMorph/Qabas pages/download form; Wiktionary/Wikimedia/CC; CAMeL package licenses. Links and uncertainty in report.

## Principal defects
- 03 c37 erases manual decisions on rebuild.
- Wrong dictionary identities and unconstrained QuranMorph promotion, cross-candidate plurals, semantically invalid fuzzy English support.
- 20 malformed doubled-final-letter manual headwords; `rijoz` plural `:skip`; English contamination. Re-review all 188 reviewed rows.
- Raw-form pronoun identities fragment variants and include attached forms despite intended independent-only policy.
- Auto QA fails to catch semantic errors and approvals never expire.
- Waqf display drops nonboundary annotations; audio validation/fallback limits; frequency update/order mismatch.
- Final CSV omits ten current reviews; production package only 100 cards.
- Plaintext credential in 01 c1 (never used; value not copied into report).
- Missing release notices and unresolved redistribution grants.

## Important correction retained
The five QF gloss strings `None` are valid negative-word translations. Their display is not erroneous. Notebook 03's default pandas CSV parsing loses them as NaN; Notebook 04 preserves them correctly.

## Outstanding external/acceptance questions
- Audible identity of every selected recording and full-deck media availability.
- Independent expert certification of linguistic content.
- Historical acquisition grants and permission for public content/audio redistribution.
- Android/iOS/desktop visual rendering and accessible playback.
- Portable clean-install/network rebuild and future GUID/schema migrations.
These are explicitly UNVERIFIED or future release gates, not concealed unfinished diagnostics.

## Evidence retention
Scripts, logs, samples, hashes and isolated generated artifacts remain in `audit_evidence/` (approximately 646 MB before any future cleanup). No cleanup was performed on resumption. Some artifacts are intentionally invalid/test-only: `faults/fake.mp3` contains HTML, `audit_full_no_audio.apkg` omits audio, and rank-test packages deliberately change ranks. Never distribute these as the deck. Expensive replay is unnecessary for reading the report.

## Remediation planning — completed
- Created `REMEDIATION_PLAN.md` from the completed audit/handoff/checkpoint and retained diagnostics; no expensive replay, external research or sampling repeated. No production files/data changed during planning.
- Register preserves D01–D18 and adds P01–P18 for audit caveats/latent risks, with impacts, dependencies, regeneration/review requirements, seven source-rights work packages, Phases 0–6 and R01–R17 acceptance tests. These are proposals, not implemented fixes.
- Post-audit source-only commit `8aee8e2` externalized 01 credentials and stripped notebook outputs. Verified current c1 uses environment configuration. Rotation/exposure remains unverified. Original audit hashes describe the earlier snapshot and must remain intact.
- Current `.gitignore` excludes all manual decisions, inputs/generated data, media and audit evidence. GitHub is NOT a demonstrated backup of human review; private snapshot/restore is the first implementation step.
- Review policy: retain all decisions/history; targeted confirmation of all 188 accepted rows, prioritizing known corruptions; expire only materially changed/unsupported field approvals and dependencies. No automatic inheritance across identity splits/merges. Ninety pending rows and expanded risk queue resume after stable generation/package/review gates.
- Exact next steps, if implementation is authorized: Phase 0 private manifest/snapshot/restore, credential exposure disposition; D01 overwrite protection; early source-viability checks; input/identity contracts and old/new ID migration design. Do not execute production 03 before decision preservation is proved. See plan's ordered 15-step sequence.

## Plan extension — Python workflow and agents
- Integrated required M01 notebook→structured package/CLI migration into `REMEDIATION_PLAN.md`: cell/module map, side-effect boundaries, parity versus intentional fixes, stage manifests, thin notebook cutover before Phase 5, rollback and R18 workflow tests. No implementation performed.
- Added capacity/delegation plan: session ceiling four total including primary; normally Astra High primary + two Sol engineering workers, fourth only for independent tests/media work. Waves W0–W6 specify objectives, model/effort, ownership and integration gates; Low Sol reserved for editorial work. No agents spawned.
- Primary retains novel evidence evaluation, Arabic/identity/rights judgments and final verdicts. Workers implement approved contracts/tests; separate worktrees/output paths, single expensive build owner and no concurrent decision/cache/Anki writes.
- Next steps remain planning-only unless implementation authorized: private snapshot/restore, then M01-A contracts/map and D01 safeguard; follow revised 15-step sequence and W0–W1. Existing audit evidence remains authoritative; no expensive diagnostics repeated.

## Persistent workflow preferences — 2026-11-07
- Added root `AGENTS.md` as the future-session entry point. Four-agent shorthand means Astra High primary + three Sol workers (pipeline, review/package, test/media), with specified effort levels and dependency/ownership rules; no agents launched for this documentation step.
- Recorded standing user authorization: commit coherent progress when reasonable, push at completed steps, preserve ignore/private-data protections, and checkpoint after substantial work plus roughly every 10–15 minutes during sustained work or immediately before usage cutoff.
- Linked instructions from the remediation plan. This step changes documentation only; remediation remains unimplemented. Branch: `main`; documentation commit/push is the next action. Verify Git history/remote status on resumption rather than assuming an in-progress push succeeded.
- Next implementation action, when authorized: Phase 0 private snapshot/restore, then M01-A stage contracts/map and D01 protection.

## Remediation branch — 2026-11-07
- Created `remediation` from clean `main` at `97e4eb1` at the user's request. Future remediation work belongs on this branch; no implementation has started.
- Next: Phase 0 private snapshot/restore, then M01-A contracts/map and D01 protection when implementation is authorized. Verify upstream push status with Git on resumption.

## Steps 1–2 implementation — 2026-11-27
- Branch `remediation`. Private pre-edit snapshot completed at sibling `CompleteQuranVocabulary-private-backups/2026-11-27-pre-remediation`: 696 entries; regular files copy/hash verified; 278 decisions / 188 accepted restored with parsed equality, both frozen pickles restore/hash verified. Historical audit manifest preserved; current manifest, baseline IDs and environment recorded privately. Same-disk copy only; off-device backup unavailable.
- D16 environment externalization retained. Rotation/external exposure UNVERIFIED; owner revocation evidence still needed, authenticated reacquisition deferred. See `docs/STATE_PROTECTION.md`.
- M01-A map/contracts documented in `docs/PYTHON_WORKFLOW.md`; dependency-free package/CLI skeleton and protected output context implemented. Computation extraction remains step 4; no full build claimed.
- D01: 03 c37 writes exclusive-create `manual_lexeme_review.proposed.csv`; durable CSV unchanged. Review-store prototype provides lossless legacy migration representation, duplicate guard, lock + revision conflict detection, and prior-byte history. Legacy review CLIs not migrated; no production decision migration performed.
- Tests: `PYTHONPATH="$PWD/src" python3 -m unittest discover -s tests -v` — four tests PASS (history/stale/lock/schema semantics, output protection/interruption, notebook decision path, CLI no CWD writes). Next: finish step 3 source viability inventory, then commit/push milestones; step 4 extraction follows only after scope assessment.
- Step 3: `docs/SOURCE_VIABILITY.md` inventories sources, retained authoritative evidence, conditional choices, grant requirements and replacement impacts. Existing research reused, no new legal clearance asserted. Actual source suitability for full intended distribution remains OPEN pending historical grants; no third-party contact/acquisition performed.
- Added `docs/PYTHON_WORKFLOW.md` map and accepted v1 boundaries; README now distinguishes the skeleton from extracted computation. Next executable work is step 4 isolated 01/03 extraction; before new source-dependent review/acquisition resolve source viability and credential gaps. Steps 1–3 implemented to locally verifiable extent; off-device backup, revocation and private grants remain external follow-ups.
- Foundation committed as `f8482de`. Final hash comparison confirms manual CSV, both frozen pickles and final lexicon unchanged from snapshot. Four regression tests PASS; `git diff --check` PASS. No notebook/full-build rerun, new audio download or production review edit occurred. Source inventory/checkpoint documentation is the next commit; verify push status from Git on resume.

## Steps 4–6 in progress — 2026-11-28
- Work branch `remediation`; user authorized steps4–6. Root Sol handles mechanical integration; Astra High delegated identity/linguistic adjudication, Sol High extracted 03 evidence in disjoint files.
- Added ordinary callable corpus parser/joins, evidence aggregation, optional frequency report, CLI cached corpus/evidence stages and isolated manifest outputs. No notebook runtime/exec, network or production decision writes in extracted stages. `builds/` ignored.
- Astra-approved `docs/IDENTITY_POLICY.md`: exclude only same-word preposition-governed PRON stems (1,910), retain independent prefixed pronouns, six explicit aliases; expected candidate75,975 segments/4,843 IDs. Mixed old-ID populations require occurrence-level mapping; all15 numerical homographs preserved. No Anki collection/manual migration allowed in this scope.
- New corrected path preserves literal None glosses, uses validated Tanzil coordinate tokens with raw QuranMorph provenance (208 extra-nun anomalies; encoding comparison has only audited12:39:1 and12:41:1 residuals), rejects null/conflicting duplicate coordinates and derives frequency denominator/tie-break.
- Initial11 synthetic tests PASS. Full extraction parity is running once via CLI into ignored `builds/step04-parity`, log `/tmp/cqv-step04-parity.log` (session4012). Do not start duplicate legacy replay; compare generated frozen columns against retained originals when it completes. Then run one corrected candidate, verify deltas and produce diff report, tests, commits/push. Source/raw/manual files remain unmodified.
- Step 4 parity verified: ordinary Python evidence extraction reproduces all 34 frozen vocabulary columns (4,875 rows), all 39 occurrence columns (77,885 rows), and exact merged corpus dataframe. Report: `builds/step04-parity-recovered/parity-verification.json`; comparator `tools/compare_cached.py`. Optional nested CSV duplication caused memory pressure and was interrupted after preserving completed tables; no complete-stage claim for that aborted run. CSV exports made opt-in/streamed for future runs.
- Astra policy approved for isolated candidates: exact prepositional bound-pronoun predicate, 1,910 exclusions, six explicit aliases, expected 75,975 segments / 4,843 IDs. `docs/IDENTITY_POLICY.md` preserves evidence and migration restrictions. No collection/decision migration. Corrected candidate currently running once at `builds/step06-corrected`; inspect `/tmp/cqv-step06.log`/session before resuming; do not duplicate it.
- Step 4 extraction committed/pushed `1eea595`; step 5 approved policy committed/pushed `f2166eb`. Candidate computed successfully at `builds/step06-corrected/result`: complete stage manifest with source/code/output hashes, corrected orthography inventory, mapping and frozen tables. Delta verifier is running once (session 26556); check existing report/log before restarting. 24 targeted tests passed before adding merge-survivor summary regression.
- Migration summary review identified that merge survivors also require review even if their own old ID retained all its occurrences. Summary code corrected; authoritative verified migration table will be emitted separately from the original candidate's provisional summary. No scheduling or manual history migrated.

## Steps 4–6 completion — 2026-11-28
- Step 4 full legacy-profile table parity PASS (34/39 columns; exact merged dataframe). Extraction commit `1eea595`, policy commit `f2166eb`, both pushed to `remediation`. No notebook execution at runtime; CLI uses explicit local inputs/output directories.
- Step 6 isolated complete candidate: `builds/step06-corrected/result/manifest.json`; 75,975 selected segments, 4,843 IDs, 75,489 included orthographic words. All 1,910 exclusions and 254 alias occurrences mapped; 26 IDs retired, six aliased, all 15 numerical homographs retained. Five valid `None` glosses preserved. Frequency report deterministic by frequency/ID.
- D09: canonical coordinate-only Tanzil word map with raw QuranMorph retained; 208 extra-nun anomalies quarantined among 6,191 total string differences (mostly encoding, not errors). Two refined QAC/Tanzil and two ordinary-alef auxiliary exceptions explicit; unreviewed source-text differences rejected. Actual learner-facing 04 integration remains step 7+.
- Verification: `tools/compare_cached.py` and `tools/verify_candidate.py`; persisted `parity-verification.json` and `candidate-verification.json`. Authoritative identity review map is `identity_migration_verified.csv` (hashed in verification report), correcting provisional build summary flags for merge survivors. Final implementation generates correct flags directly. Source/output hashes checked; original raw/manual/frozen/final files untouched.
- Astra High final assessment: PASS for isolated identity/structural candidate, not deck/readiness certification. Six survivors need identity/content review; maA/laA downstream definitions need inspection of restored negative gloss evidence. 186 root diffs are nan→empty representation only; 4,792 rank diffs reflect population/tie ordering, neither alone requires lexical rereview.
- Next: step 7 extraction of 04 and approved linguistic conventions/candidate identity corrections; do not resume manual review or import/retire notes yet. Private source grants, credential revocation and off-device backup remain unresolved. Complete final targeted tests/diff checks and commit/push step 6 implementation; inspect Git for completion on resumption.

- Final step 6 checks: 27 targeted unittest cases PASS; `git diff --check` PASS; SHA256 comparison to private snapshot confirms manual decisions, root-level frozen tables, final lexicon, QF and QuranMorph inputs unchanged. No full 04/APKG/audio build or Anki collection mutation. Optional nested CSV writer regression passes; CLI frequency report works outside repository CWD.
- Future builds also reject implementation changes during a run, record installed package versions and require the adjudicated QAC source hash for corrected-v1. Final code is ready for step 6 commit/push; verify branch log/upstream status on resume.

## Steps 7–9 in progress — 2026-12-02
- User authorized steps7–9; work remains on `remediation`, starting from `abb8fc9`. Astra High authored/adjudicated `docs/LEXICAL_POLICY.md`; Sol High extracted 04 stages in disjoint modules. Later Astra test-writing turn hit its usage limit; primary is implementing the already-specified oracles, not inventing new semantic acceptances.
- Behavior-preserving 04 extraction now in `finalize/legacy.py`, `context/legacy.py`, `media/legacy.py`, `anki/legacy.py`. Explicit offline defaults and strategy hooks; network/package calls lazy/explicit. Original16fields/IDs/GUID/template constructor retained. Known legacy flaws remain isolated characterization paths.
- Full ordinary-function parity PASS: final4,875×31 and context77,429×11 match every retained audit value. Evidence `builds/step07-parity/result/parity.json`; command `tools/check_finalize_parity.py ROOT OUTPUT`. No production writes/audio/network/package invocation. This replay was necessary to validate newly extracted04, not repeat original audit.
- Corrected lexical selection implements policy: exact vocalized retrieval, snapshot+entry+sense/form references, explicit morphology/POS conflicts, no singleton/fuzzy/inflection promotion, linked plural/sense validation, raw all-tier word-gloss evidence, manual integrity quarantine regardless Reviewed. Nine specified lexical-gold tests PASS; no production acceptance records exist, so lexical fields remain explicit unresolved or unconfirmed legacy previews (not certified).
- Display-preserving context implementation in `context/corrected.py` is drafted; exact source spans retain all annotations, ordinary-stop/ayah rule unchanged, initial-shadda key operates by combining cluster. Next: context regressions, corrected finalized CLI/manifest run against step06candidate, inspect/prove deltas, commit/push milestones. Manual CSV/production outputs untouched; step10media validation and step11collection migration remain outside scope.
- Full legacy04 parity PASS: `builds/step07-parity/result/parity.json`, final4,875×31 and context77,429×11 zero differences. Current48 targeted tests PASS, including nine specified lexical gold groups and six display/Unicode/context groups. No speculative lexical replacements accepted; zero new production adjudications.
- Starting one corrected offline finalize run: `PYTHONPATH="$PWD/src" CompleteQuranVocabulary/bin/python -u -m quran_vocab.cli finalize --input-dir "$PWD" --evidence-dir "$PWD/builds/step06-corrected/result" --output-dir "$PWD/builds/step789-finalized"`; log `/tmp/cqv-step789-finalize.log`. Runtime rejects changed source/code hashes. Do not modify src modules or launch duplicate full finalizations while it runs. Then verify source-span reconstruction, gloss order, selected coordinates, invalid associations/manual quarantine, and protection hashes; save report before commits.

## Steps 7–9 completion — 2026-12-02
- Extraction milestone `1079382`: explicit 04 lexical/context/media/package modules, exact full-table parity (4,875×31 final;77,429×11 context). `docs/LEXICAL_POLICY.md` is the approved policy; no finite production semantic overrides were approved.
- Corrected CLI finalization completed once at `builds/step789-finalized/result/manifest.json` using the hash-verified step06 evidence. Output `review_candidates.pkl/.csv` and `context_map.pkl`; no production/root-level dataset/decision/APKG replaced. Legacy modules remain reference-only; full CLI cutover/package/media fixes are later gates.
- `tools/verify_finalize.py` PASS:4,843 lexemes,75,975 raw all-tier occurrence evidence records,77,429 context coordinates,10,515 exact source windows. Every selected lexical segment/word/context/gloss/reference/planned audio coordinate and location-tag set synchronized. Original annotation counts retained: no-stop68,paired12,sakt7,rub199,sajdah15. Audible identity and context semantic completeness remain explicitly unverified.
- Lexical resolver no longer treats fuzzy English, QuranMorph singleton, inflection/relaxed lookup or first match as acceptance. Entry/sense/plural IDs bind source/content; incompatible/foreign/stale/relation-only references rejected. Source-citation/manual previews are not accepted lexical fields. No production acceptance ledger supplied:0 accepted entries,all4,843 NeedsReview,187 nonempty legacy definition previews.
- 188 original reviewed records retained;28 rows have quarantine signals (25 terminal-repeat field signals,3 malformed-Arabic fields,1 reserved command,1 Arabic-in-English signal, overlap). Signals are not28 newly confirmed errors. Original manual values remain in raw legacy records; none auto-trimmed/migrated. All188 still need targeted confirmation at step13.
- 54 targeted unittest cases PASS; `git diff --check` PASS. SHA256 checks against private baseline confirm manual CSV, old frozen tables/final lexicon, QF/QuranMorph/Tanzil unchanged. No network/audio availability checks, new APKG or Anki collection changes.
- Next: step10 audio mapping/listening evidence plus validated media/cache/fallback and realized manifests. Do not resume human acceptance or import corrected/retired IDs yet. Verify current Git log/upstream for final lexical/context commits and push completion before continuing.

- Final hardening: optional adjudication ledgers reject duplicate JSON keys/boolean acceptances; bad upstream hashes fail before pickle execution. Candidate evidence ordering is canonical by bound entry ID, avoiding hash-seed/retrieval-order drift. 54 tests PASS. One final offline build from the committed source will establish exact final-code provenance after these new guards; this is not a repeat of the original audit. First candidate remains immutable at `builds/step789-finalized/result/`.
