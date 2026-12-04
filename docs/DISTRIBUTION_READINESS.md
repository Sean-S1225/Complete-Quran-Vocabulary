# Distribution and readiness gates

As of2026-12-03, no public release or trusted personal-study package is certified.
This document reuses retained primary-source research in AUDIT_REPORT.md §9 and
docs/SOURCE_VIABILITY.md. It does not refresh historical grants, resolve legal
ambiguities, contact rightsholders or infer permission from accessible downloads.

## Implemented safeguards

- Experimental packages embed source links and the exact comment-block notices
  from the hash-bound local QAC and Tanzil snapshots in Anki's deck description.
  Matching `source-inventory.json` and `source-notices.html` accompany the APKG;
  both are included in its external manifest's output hashes. No raw verse/data
  rows are copied into notice extraction. Notice presence is not permission.
- Finalization retains upstream QAC/QuranMorph hashes as well as direct sources,
  the field-review store hash and source/code provenance. Runtime/build changes
  cannot silently resume an incompatible candidate.
- `quran-vocab readiness` verifies the finalization/media/package chain, actual
  packaged SQLite/fields/media, lexical statuses, listening coverage and optionally
  package-hash-bound real Anki reimport evidence. It writes a blocked-gate report;
  it never publishes. The public release path remains disabled.
- A rights ledger is optional input for evidence tracking. Boolean clearance,
  missing/stale snapshot references, missing attribution/evidence or any unresolved
  acquisition/storage/modification/redistribution scope do not count as clearance.
  Recorded scope evidence still requires qualified human interpretation and
  compatibility review; it is not a legal verdict made by software.

## Unresolved source-specific work

| Component | Required evidence before release |
| --- | --- |
| QAC | Applicable combined download/license/FAQ scope, attribution and embedded Tanzil notice; clarify permitted derivation. |
| Tanzil | Preserve full source notice and link; clarify excerpt/highlight/annotation treatment under actual terms. |
| Quran.Foundation/Quran.com | Recover acquisition and ongoing-storage permission; explicit content-package and recording-specific redistribution scope. No new API/download use authorized by this work. |
| QuranMorph/Qabas | Actual dataset version/acquisition grant/license and required attribution, rather than a third-party assertion. |
| Wiktionary/Kaikki | Local snapshot provenance, applicable entry/page attribution and exceptions, modification/share-alike treatment. Entry IDs/sense links support traceability but are not a complete public attribution bundle. |
| CAMeL/CALIMA | Separate software/database and diagnostic-output scope; frozen evidence is not automatically distributable. |
| Tooling | Runtime packages are not bundled Python software in APKG; preserve applicable notices if later distributing an executable/environment. Original project code has not been assigned a new blanket license by remediation. |

The audio-free candidate removes recording redistribution from that particular
APKG, but still includes text/metadata from other unresolved components. It is
not cleared for public distribution. A future source replacement can invalidate
identity, lexical and context reviews; resolve viability before mass review.

## Rights evidence shape

Private ledger `sources` is keyed by qac, tanzil, quran_foundation, quranmorph,
wiktionary_kaikki; audio is required if recordings are actually bundled. Each
record needs `snapshot_sha256`, `reviewer`, `license_or_grant`,
`attribution_decision`, nonempty `evidence_refs`, and a `scopes` object whose
acquisition/storage/modification/redistribution values describe the recorded
scope. Only the exact value `allowed` counts as affirmative evidence. Audio's
snapshot reference is the sorted list of bundled recording SHA256s. Keep private
permission correspondence outside Git. Do not fabricate ledger entries to pass
a gate. A grant may require additional conditions not expressible in this small
schema; human review remains necessary.

## Readiness command

```bash
quran-vocab readiness --finalized-dir builds/my-build/finalized/result \
  --media-dir builds/my-build/media/result --package-dir builds/my-build/package/result \
  --output-dir builds/my-readiness
# Optionally: --rights-ledger PRIVATE_FILE --import-evidence HASH_BOUND_JSON
```

Remaining human gates include188 legacy confirmations, expert semantic gold and
risk-based lexical review, context adequacy, listening/mapping gold, real mobile
and accessibility checks, plus rights and private off-device recovery. The
readiness report intentionally cannot turn these into PASS from unit tests.
Full population, a valid APKG, no duplicate notes and stable schedules are useful
engineering evidence, not proof that the deck teaches correct Arabic.
