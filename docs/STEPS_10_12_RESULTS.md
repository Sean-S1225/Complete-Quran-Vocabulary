# Steps 10–12 — implementation and acceptance record

2026-12-03, branch `remediation`. Engineering work through step12 is complete;
external acceptance gates below remain open. Step13 has **not** started. This is
an experimental review package, not a validated learning deck or public release.

## Step10: synchronized media and listening workflow

The offline resolver preserves the complete occurrence preference ordering,
records candidate counts/digests and bounded attempts, and moves source text,
reference, rough English support and audio coordinates together when falling
back. Its ledger requires attributed, coordinate/URL/byte-hash-bound human
listening, complete-word/boundary observations and meaning evidence. Without
those records audio is omitted; strict audio-required mode fails. Full and
stratified gold listening queues are generated for future human work, not marked
accepted by software.

The immutable SHA256 cache uses locked atomic indexing. MPEG frame checks,
ffprobe and full ffmpeg decoding reject HTML, malformed/truncated streams and
corrupt entries. All188 existing local MP3s passed byte/frame/decode validation
without modification (`builds/step10-media-inventory/result/`). This does not
certify audible identity, rights or complete spoken boundaries; frame-aligned
truncation without an authoritative declared length remains intrinsically
undetectable by structural checks alone. CLI operations make no audio requests.

## Step11: Anki identity, updates and scheduling

The16 fields, model1607392319, deck2059400110 and vocabulary-derived GUID
namespace remain stable. Source-generated tags have exact ownership rules;
custom additions, including Quran:: prefixes, survive the explicit reconciliation
plan. Coupled lexical and occurrence fields conflict together so local edits
cannot silently combine a new reference with old audio/context. Identity migration
is plan-only: retired/alias histories are never automatically deleted or merged.

`builds/step11-backend-final/anki-verification.json` records PASS in disposable
Anki26.9.4: repeated imports, real review-log/scheduling preservation, local-field
and tag conflict workflow, if-newer retention, backup creation, and repositioning
only never-studied active new cards. Suspended, filtered and reset previously
studied cards remain untouched. An APKG import alone does not reposition existing
new cards. The supported scheduler adapter requires a backup and is not invoked
automatically against a user's collection.

**Do not import this candidate into an existing study collection without a
backup and reviewed conflict plan.** It shares the old model/deck identity.
Always-update can overwrite local fields/tags; if-newer can retain stale generated
content. Close Anki before the read-only `snapshot-collection --collection PATH
--output-dir DIR` command. `plan-update --previous-manifest OLD --incoming-manifest
NEW --snapshot SNAPSHOT --output-dir DIR` produces proposals only, with no apply
operation. Adjudicate conflicts before any separately authorized update.

## Step12: structured offline build and notebook cutover

The four active notebooks are now read-only artifact clients using an explicit
CQV_ARTIFACT_DIR and hash checks. They contain no independent build algorithms,
package installation or decision writes. Historical algorithms remain in Git at
`0dcc303`, the private backup and clearly named legacy characterization modules.

The installed console runs evidence → finalization → media → package, with
immutable stage references, source/runtime fingerprints, atomic progress state,
output isolation and resume validation. Pickles require trusted local sources;
hashes establish integrity against the recorded manifest, not authenticity of
untrusted inputs. Failed locks are not automatically stolen: establish that the
old process is dead before any manual recovery. Public/trusted release is rejected;
`--experimental` is required. The validator always reports release_ready=false.

A new CPython3.11 macOS environment with no inherited site packages installed
`requirements-runtime.lock` and the editable project, passed `pip check` and all
**77 tests**. This is a pinned lean cached-runtime baseline, not a hash-locked,
cross-platform full CAMeL/authenticated acquisition installation. FFmpeg and Anki
are separately installed validation tools.

Executed successfully from that clean environment:

```bash
quran-vocab build --input-dir "$PWD" --output-dir "$PWD/builds/step12-full" \
  --cache-dir "$PWD/builds/validated-cache" \
  --evidence-dir "$PWD/builds/step06-corrected/result" \
  --finalized-dir "$PWD/builds/step789-committed/result" --experimental
quran-vocab validate --stage-dir "$PWD/builds/step12-full/package/result"
# Same build command with --resume: complete without repeating completed stages.
```

Actual executable: `builds/step12-clean-venv/bin/quran-vocab`. Reused verified
upstream artifacts rather than replaying the expensive completed audit. Package:
`builds/step12-full/package/result/review-candidate.apkg`, **4,843 notes, no audio**.
Manifest SHA256: `06f2b346637a62a5c89a1ccc78348132c786f1443a7aecc4d86cff6f9cd94b37`.
Build runtime source commit: `f8bdd13`. All4,843 candidates remain NeedsReview;
there are zero newly accepted dictionary entries.188 legacy reviewed records are
preserved, not silently approved or migrated.

`tools/check_full_package.py` imported the complete package twice in a new
Anki26.9.4 collection. All notes/cards, GUIDs, tags and fields passed, accounting
only for Anki's expected Unicode NFC normalization. Initial new-card ranks were
1–5; SQLite integrity passed. Evidence:
`builds/step12-native-final/verification.json`. No user collection was opened.
Three previews use actual Anki answer rendering. Isolated headless Chrome
screenshots inspected at1100px and520px show legible Arabic/RTL, wrapping of the
longest context, target highlight, rough-support and unresolved/audio labels.
The390px screenshot was clipped by the headless window/viewport behavior and is
not accepted as mobile evidence. Browser previews do not certify AnkiMobile,
AnkiDroid, screen readers, font availability, night-mode contrast or playback.

## Remaining gates and stopping point

PASS:77 regression tests; lean clean install/dependency check; full offline
candidate build/resume/structural validation; disposable Anki import and scheduler
checks; limited browser rendering smoke.

UNVERIFIED: human listening/mapping gold acceptance, expert semantics, mobile and
accessibility acceptance, source grants/complete notices, credential revocation,
off-device backup, full acquisition installation and broader platform support.
Audio cache validation is PASS WITH CAVEAT, not audible certification. No public
release or blanket resumption of human approvals is authorized by these results.
Step13's fingerprinted decision migration and confirmation of legacy rows is
next only upon further instruction. Stop here as requested.
