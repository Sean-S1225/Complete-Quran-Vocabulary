# Supported review workflow

The `quran-vocab` CLI is authoritative. The root `manual_review.py` and
`qa_review.py` entry points are retired; their historical CSV writers must not be
used to bypass evidence expiry. The old CSV remains a protected, unchanged input.
No new human confirmation was supplied during implementation. An unchanged
one-to-one legacy identity is counted confirmed only after all three current
field decisions pass; changed identities remain pending explicit adjudication.

## Prepare, inspect and preserve

```bash
quran-vocab review prepare \
  --finalized-dir builds/step789-committed/result \
  --evidence-dir builds/step06-corrected/result \
  --legacy-csv manual_lexeme_review.csv --output-dir builds/my-review-queue
```

The immutable result contains a v2 review store, risk-prioritized queue, complete
188-row legacy confirmation list and explicit gate report. All278 legacy rows
are preserved exactly, including notes and blanks. Blanks do not infer absence;
old Reviewed=True does not establish a new approval. Retired and merged identities
remain archived and mapped; no study history is changed. The mapping is derived
from hash-verified coordinate records, not the provisional historical summary.

Only scoped evidence collection is currently supported. Expert semantic gold,
source acquisition/storage viability and listening/client acceptance remain open;
complete-card approval and public release stay blocked. Quarantine is a warning
for human adjudication, not automatic spelling correction. Inspect the original
forms and sources before resolving terminal repeats or malformed values.

Copy `result/review-store.json` to a private working location such as
`review-data/current.review.json` (ignored by Git); keep the result immutable.
Back up this working directory privately and off-device. Its adjacent history
contains the exact previous revision before each save. No automatic lock stealing:
establish that a previous process is dead before investigating a stale lock.

## Explicit single-field proposals

Each proposal names the current candidate manifest and a single Vocabulary ID /
field. Supported fields: headword, plural, definition. Modes:

- `inherit`: explicitly accept the current displayed suggestion, with empty value;
  changing that suggestion expires this decision.
- `replace`: provide supported content; unrelated automatic suggestion changes do
  not discard the explicit replacement, but material evidence changes expire it.
- `suppress`: explicit plural absence only, with empty value. Headword and
  definition cannot be suppressed. A blank inherited plural is still unresolved.

Example structure (placeholders must be replaced with real human evidence):

```json
{
  "finalize_manifest_sha256": "<current manifest SHA256>",
  "vocabulary_id": "<Vocabulary ID>",
  "field": "definition",
  "decision": {
    "mode": "replace",
    "value": "<reviewed English definition>",
    "evidence_fingerprint": "<queue fingerprint for definition/replace>",
    "reviewer": "<actual human reviewer>",
    "reviewed_at": "<ISO8601 timestamp with timezone>",
    "evidence_refs": ["<resolving source/sense/adjudication reference>"]
  }
}
```

The software checks schema, attribution and fingerprint, not whether a reference
proves Arabic semantics. Commands cannot be saved as content. Structural/malformed
content is rejected. A legitimate repeated terminal base letter may be accepted
only with a separate `integrity_adjudication` object whose
`suspicious_terminal_base_repeat` value is a nonempty list of supporting evidence
references; letters are never silently removed.

```bash
quran-vocab review record --store review-data/current.review.json \
  --finalized-dir builds/step789-committed/result --proposal review-data/proposal.review.json \
  --expected-revision '<SHA256 of current working store bytes>'
```

Concurrent/stale writers fail closed. Reload and reconcile rather than overwriting
someone else's work. Duplicate JSON keys and boolean/non-object decisions fail.
Identity/archive changes require explicit migration; ordinary writes cannot erase
legacy records or other field decisions. Full previous bytes remain in history.

## Build without mutating decisions

```bash
quran-vocab build --input-dir "$PWD" --output-dir builds/reviewed-candidate-v1 \
  --cache-dir builds/validated-cache --evidence-dir builds/step06-corrected/result \
  --reviews review-data/current.review.json --experimental
```

Do not pass `--finalized-dir` with `--reviews`: accepted headwords must participate
in fresh occurrence ranking. Changed examples must produce fresh realized
context/audio provenance and listening references. Builds fingerprint the input
store, never save decisions and refuse changed-input resume. A stale field
acceptance is preserved in the store but is not applied to cards. Rank, tags,
notice-only changes and CSS do not expire lexical evidence. Source/morphology,
occurrence or candidate changes do. Semantic-policy changes require a policy
version bump; runtime hashes alone are deliberately not a semantic oracle.

The package remains Experimental/NeedsReview. Lexical-field acceptance alone does
not certify context, audio, source rights or the complete card. Re-run `review
prepare --previous-store ...` against a stabilized baseline for an updated queue;
new identities require migration rather than silent ID guessing.
