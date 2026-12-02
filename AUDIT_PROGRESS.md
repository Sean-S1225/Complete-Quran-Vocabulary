# CompleteQuranVocabulary — resumable checkpoint

Updated 2026-12-02 (America/New_York). Branch: `remediation`.

## Current state

- Original audit complete. Locally actionable remediation steps 1–9 implemented; **step 10 is next**. Read `AGENTS.md`, `REMEDIATION_PLAN.md` and the implementation documents before continuing.
- Runtime code: `b9e5326`; Notebook04 extraction/policy milestone: `1079382`. Earlier source/evidence extraction: `1eea595`; identity policy: `f2166eb`; corrected corpus: `abb8fc9`. Check Git log/status/upstream for the final documentation commit and push status rather than assuming a pending push succeeded.
- **54 targeted tests PASS**, full legacy-table parity PASS, corrected candidate synchronization/provenance verification PASS. This is not full semantic/audio certification or a release verdict.
- All **4,843 current candidates remain NeedsReview**. No production dictionary entry/sense/plural acceptances were supplied. Healthy legacy fields are explicitly unconfirmed previews, not fresh approvals. No new APKG/import, source acquisition, audio download or collection migration occurred.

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

## Exact next work / unresolved gates

1. Inspect Git status/upstream and this final artifact before new work. Do not redo complete01/03/04 parity or original sampling/research without a specific gap.
2. **Step10:** resolve permitted audio access and listening-backed coordinate mapping (especially formula/provider disagreements); implement validated/atomic cache/media writes, full preference ordering/fallback, and realized-choice manifests. Preserve annotation-aware context and raw gloss synchronization when moving examples. Existing legacy media adapter is not corrected.
3. Step11: explicit reversible ID retirement/merge and scheduler/import behavior; preserve all studied histories. No package import automatically retires obsolete IDs. Step12: complete workflow cutover, rendering and clean-install/release build gates. Step13: fingerprinted QA/decision migration and human confirmation; do not resume blanket approval now.
4. Still open: expert semantic/audio acceptance, historical source grants/storage/redistribution, complete notices, credential revocation/exposure disposition, off-device backup, portable pinned runtime, client visual/accessibility tests. These do not become PASS because structural tests pass.
