# CompleteQuranVocabulary — project state

2026-12-03 · branch `remediation` · assessment after work on steps13–15.

## Where we stand

**The engineering pipeline can now produce a reproducible experimental Anki
package, but the project does not yet have a complete, trusted deck for daily
study.** Public release is also blocked. The main remaining work is substantive
Arabic review and source clearance, rather than making notebooks execute.

We have moved from a populated deck that could silently promote incorrect
headwords/definitions to a workflow that exposes uncertainty, preserves human
work, and keeps unsupported answers out of accepted fields. That is a substantial
improvement in safety and reproducibility; it also makes the remaining content
work visible. Completing fifteen numbered engineering steps cannot honestly be
translated into a percentage of linguistic readiness.

| Measure | Current evidence |
| --- | --- |
| Candidate vocabulary identities |4,843 under the corrected inclusion/identity policy |
| Included lexical segments |75,975;75,489 included orthographic-word coordinates |
| Package size |4,843 notes in the experimental candidate |
| Accepted dictionary selections |0; no new production adjudications supplied |
| Evidence-bound human field decisions |0 in the actual migrated store |
| Definition content |187 unconfirmed legacy previews; the remaining4,656 display no lexical definition |
| Existing human work |278 original rows preserved exactly;188 previously reviewed rows await confirmation;90 were pending |
| Quarantine |28 candidates carry overlapping integrity signals; this is not28 newly proven linguistic errors |
| Audio in candidate |0; uncertified audio deliberately omitted |
| Existing recordings |188 local files passed byte/frame/decode checks; audible identity remains unverified |
| Personal trusted study / public release |Not ready / not cleared |

The experimental APKG should be used for inspection and review, not treated as a
validated learning deck. Absence of an accepted definition does not prove the
underlying word is wrong; it means we do not yet have sufficient adjudication to
teach its meaning with the intended assurance. No measured error rate or reliable
remaining-hours estimate follows from the audit samples.

## What has been done

The original audit reconstructed the pipeline, reproduced the old computation,
checked source coordinates and Anki import behavior, investigated licensing, and
established eighteen defects plus eighteen additional risks. That historical
report remains evidence of the original system, not an up-to-date description of
every corrected function.

Steps1–12 protected existing work, extracted the notebooks into a structured
Python package, corrected corpus identity/inclusion and source alignment, and
replaced unsafe lexical acceptance with explicit evidence requirements. Context
now preserves source spans/annotations and rough English support. Media uses
validated bytes, a content-addressed cache, listening-bound eligibility and
synchronized fallback records. Stable Anki identities, local-update conflicts,
review-history preservation and new-only ordering were tested in disposable Anki.
The four active notebooks are now read-only clients. The CLI builds isolated,
manifest-bound experimental outputs and checks compatible resume.

Steps13–15 added:

- A lossless versioned review store and risk-prioritized queue, including all188
  legacy confirmations. Legacy Reviewed=True never becomes a fresh approval.
- Explicit per-field inherit/replace/suppress decisions, attributed evidence,
  content-sensitive approval expiry, unconditional integrity checks, stale-writer
  rejection and immutable previous-byte history. A rank/tag/CSS-only change does
  not invalidate a lexical replacement. Material identity/evidence changes do.
- Supported review CLI commands; old interactive CSV-writing entry points retired.
  Builds consume decisions without changing them and rerun occurrence ranking
  before media selection when a reviewed headword changes.
- A fresh versioned full candidate build using the migrated store. With no new
  approvals supplied, all teaching fields/tags/GUIDs/ranks remain identical to the
  step12 candidate. No invented linguistic corrections were applied.
- Source inventory and exact local QAC/Tanzil comment notices embedded in the Anki
  deck description and hash-tracked sidecars. This improves attribution but does
  not resolve missing rights or complete dictionary entry/page attribution.
- A fail-closed readiness report with actual package-chain validation, counts of
  accepted lexical fields, listening coverage, optional snapshot-bound rights
  evidence and package-bound real Anki import evidence. Public release remains
  disabled.

## What “completed steps13–15” does and does not mean

| Step | Implemented and checked | Still incomplete |
| --- | --- | --- |
|13 Review workflow |Lossless migration/queues; field decisions, expiry, CAS/history and confirmation tracking |Actual expert confirmation of188 legacy rows, gold semantics and full-card review-resume gates |
|14 Reviewed rebuilds |Versioned decision-consuming build and no-approval parity; stale decisions cannot silently apply |A real human correction pass; changed-card review and listening where required |
|15 Distribution/readiness |Source notices/inventory, blocked-gate report, full experimental package and repeated imports |Grants/compatibility/complete attribution, mobile/accessibility acceptance and final validated study/release package |

The locally actionable workflow work is substantially implemented. Human and
permission-dependent deliverables remain **UNVERIFIED / blocked**, not completed
by unit tests. Full-card approval/export is intentionally not enabled merely by
recording three lexical-field decisions.

## Evidence for the current result

The final regression suite contains84 passing tests. A fresh isolated pinned
lean CPython3.11 environment was established in step12; the current suite/build
runs in it. This validates the cached build environment, not fresh authenticated
acquisition/full CAMeL installation or every operating system.

`builds/step14-versioned/` contains the full versioned build, its source/runtime
fingerprints and `parity.json`. All4,843 semantic note records match the step12
baseline. All278 legacy CSV records round-trip exactly. No original review CSV,
source dataset or existing media file was overwritten.

`builds/step15-native/verification.json` records two actual full imports in a new
Anki26.9.4 collection:4,843 notes/cards, fields/tags/GUIDs preserved after expected
NFC normalization, initial frequency ranks1–5 and SQLite integrity PASS. Earlier
six-note experiments additionally verified review logs/scheduling, local-edit/tag
conflicts and protected new-only repositioning. No user collection was opened.

`builds/step15-readiness/result/readiness.json` reports artifact integrity and
recorded reimport PASS while semantics, listening gold, mobile/accessibility and
rights remain UNVERIFIED. Final package manifest SHA256:
`e65d814a1f77a7d565b3aef57c3fcf3702055ee7b232bb77061def859de515b4`.
Runtime build source commit:`2f41736`; the subsequent queue-confirmation/concurrency/report
refinement is separately tested and does not alter the built teaching fields.
Generated/private artifacts stay outside Git; pushed source is not their backup.

## What must happen next

1. **Resolve source viability before mass review.** Recover applicable grants and
   storage/redistribution terms for the actual snapshots, or choose evidenced
   replacements. QF and QuranMorph are particularly unresolved; Tanzil/QAC and
   dictionary adaptation/attribution scope also need decisions. Replacement can
   change evidence and require rebuilding and re-review. Existing research is
   retained in the audit/source-viability documents; no new grants were obtained.
2. **Finish private protection.** Establish an off-device backup for data/review
   history and verify restore. The existing restore-tested snapshot is same-disk.
   Resolve credential revocation/exposure disposition before authenticated access.
3. **Run a bounded expert review pilot.** After source viability is established,
   review an explicitly scoped set, perhaps50–100 useful words across frequent
   particles/pronouns and concrete nouns, including legacy anomalies. Confirm
   headword, definition, plural/explicit absence, morphology and chosen context
   against resolving evidence. Do not mechanically approve the remaining queue.
4. **Complete legacy and expanded review.** Confirm all188 previous reviews,
   preserving supported decisions and correcting only evidenced mistakes. Then
   work through the broader risk-ranked population, including rare words, verbs,
   participles, proper names, weak forms, homographs and multi-segment words.
5. **Settle audio scope.** A deliberately audio-free pilot avoids certifying
   recordings for that pilot, but still needs semantic/context/source clearance
   and an explicitly approved study export. For audio-enabled cards, establish
   listening/mapping gold and byte-bound complete-word proof, especially disputed
   formula/provider paths. Codec validation does not establish spoken identity.
6. **Validate the reviewed subset on actual study clients.** Test Anki desktop and
   intended mobile clients, Arabic fonts/marks, RTL, accessibility and import/update
   behavior with a backup and conflict plan. Browser screenshots are limited smoke
   evidence, not mobile certification.
7. **Produce a controlled study package, then consider public release.** Apply only
   current accepted decisions, rerun affected checks, inspect the exact package and
   enable a bounded approved export only after its gates are satisfied. Public
   release additionally needs complete notices/page attribution, grants and
   component compatibility. Do not infer permission from free distribution.

## How close are we to studying with it?

**A small reviewed personal-study subset is a more realistic next milestone than
releasing all4,843 cards.** The build/package machinery is largely in place, and
we can now preserve and verify the work needed to reach that milestone. We still
need real content adjudication and source viability; this is more than one final
build or a few cosmetic fixes. The current full candidate has too little
confirmed lexical content to recommend for daily study.

A complete deck is further away because thousands of fields remain unresolved,
not because Anki cannot import the package. Listening adds separate work if audio
is required. We cannot responsibly give a calendar estimate until the source
choices, reviewer capacity and pilot correction rate are known.

Operational instructions: docs/REVIEW_WORKFLOW.md and
docs/DISTRIBUTION_READINESS.md. Resumption evidence and exact commands:
AUDIT_PROGRESS.md. No publication or user-collection migration occurred.
