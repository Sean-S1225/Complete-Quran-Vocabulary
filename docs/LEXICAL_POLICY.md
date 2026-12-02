# Lexical policy v1 — D02–D06, P03, P04 and P06

Date: 2026-12-02. Scope: remediation steps 7–9, isolated candidate generation and review preparation. This policy does not certify the complete vocabulary, authorize production decision migration, or replace expert confirmation. Preserve the identity registry established in `IDENTITY_POLICY.md`.

## Evidence and purpose

The historical 03 lookup removes vowels/shadda, indexes inflected forms and stops at the first successful query; 04 promotes a unique canonical spelling or a QuranMorph singleton, pools definitions/plurals across entries, and treats English string similarity as semantic support. These are separate defects. A better spelling matcher alone cannot establish dictionary sense or repair inherited approvals.

Evidence reused: `AUDIT_REPORT.md` D02–D06 and §7, `audit_evidence/linguistic_samples.log`, `audit_evidence/deep_checks.log`, raw QAC morphology, and targeted inspection of the existing Kaikki snapshot. No notebook replay or new acquisition was needed. The local dictionary has three distinct `كتاب` records (book, plural of writer, elementary school) and two `خالق` records (adjective and noun); shared page spelling is demonstrably not an entry identifier. Some entries even contain malformed multi-clause strings tagged `canonical`, so the tag alone is insufficient validation.

## Output states and stable references

Distinguish four states: `rejected` (positive contradiction), `unresolved` (insufficient evidence), `compatible_candidate` (mechanical checks passed), and `accepted` (explicit supported identity/sense adjudication). Neither compatibility, one remaining candidate, nor a source label implies acceptance.

Recommended interfaces:

* `assess_candidate(lexeme, candidate, morphology_evidence) -> {status, reasons, matched_features, missing_features}`.
* `resolve_lexical_fields(lexeme, candidate_assessments, accepted_record, legacy_manual) -> {preview_fields, field_statuses, provenance, review_reasons}`.
* `accepted_record` binds exact Vocabulary ID, policy version, entry ID/hash, source snapshot hash, citation, selected sense IDs/hashes, selected plural form IDs/hashes, supporting morphology and adjudication/evidence reference. Accepting a citation alone does not accept every sense or plural.

Use an entry ID derived from the source snapshot plus canonical serialized complete entry content (or a stable source entry identifier plus content hash). Distinct homographs/etymologies remain distinct even with identical page word/POS. Duplicate retrieval routes to the same entry collapse only at the entry-record level while retaining all routes. Bind each sense to its entry; use source sense ID plus content hash, or an entry-bound index/hash when absent. Snapshot changes trigger reference validation; a bare sense string is not a durable foreign key.

An explicit accepted record must actually resolve to retained evidence. Reject unknown entry/sense/form IDs, content/hash mismatch, and records for another Vocabulary ID. A caller-provided `accepted=True` boolean without an evidence-bound record is insufficient.

## Retrieval and mechanical compatibility

1. Retain the query text, route (`qac_lemma`, `quranmorph`, `observed_form`), strict/relaxed normalization, matched dictionary form, its tags and source, canonical forms, entry ID and all rejection/missing-evidence reasons. Historical first-match candidates are incomplete retrieval evidence, not proof that alternatives do not exist.
2. Never accept an identity solely from an undiacritized match, fuzzy similarity, an inflection match, a first result or QuranMorph singleton. QuranMorph remains auxiliary evidence. CAMeL analyses are candidate evidence too; agreement between automatic sources is not an adjudication.
3. Exact candidate key v1: apply NFC, remove tatweel, map alif waslah `ٱ` to `ا`, and expand dagger alif U+0670 to `ا` while retaining its preceding vowel. Preserve hamza distinctions, short vowels, sukun, noninitial shadda, maqsurah/ya differences, endings and all other base letters. A separately recorded QAC-side comparison key may remove initial recitational shadda from the first base-letter cluster; never apply that transformation to dictionary citations or source display. Other annotations/equivalences are not silently erased; an unmatched form remains unresolved until a named source-specific adaptation is approved. These are **comparison keys**, never display replacements. Dagger-alif expansion and contextual initial assimilation handling are not permission to erase all vowels/shadda.
4. Do not globally identify maqsurah/ya, hamza spellings, feminine/masculine endings, dual/plural suffixes or final consonants. Final case/mood removal is permitted only as a specifically recorded comparison operation supported by the matched form's grammatical tags; it cannot supply a new citation form. An exact orthographic match still does not choose a sense.
5. Canonical citation candidates must be Arabic lexical strings, not an English clause, HTML, slash alternatives, a command, or malformed template expansion. Multiple canonical forms remain alternatives. Do not choose the first `canonical` tag. A page word with no adequate vocalization is insufficient to settle a vocalization-sensitive collision.
6. POS is a necessary guard: V requires verb evidence; PN requires explicit proper-name evidence (`name` or supported proper-noun metadata), not a common noun with the same spelling. N/ADJ alternation may be substantival and is not itself a contradiction. Unmapped/function POS means unresolved, not “allow any dictionary POS.” Preserve existing multi-POS QAC groups without inventing identity splits.
7. Compare explicit roots when both sources provide a reliable root; disagreement rejects the candidate. Root agreement is necessary in such a comparison but never sufficient (many derived forms share a root). Missing root is `unknown`, never inferred from loose spelling or an English gloss. Parse only documented structured source fields/templates; unparsed etymology remains evidence for review.
8. Derived verbal form must be compatible. Form X cannot be replaced by form I, and a form III participle cannot become a form IV participle. Explicit incompatibility rejects; absent analysis remains unresolved for transformations. Do not strip prefixes/suffixes to manufacture a perfect third-person citation for an imperfect source lemma.
9. For participles, active/passive identity is mandatory. Explicit voice conflict rejects, including conflicts reached indirectly through dictionary queries. For ordinary verbs, active/passive occurrence inflection may coexist under one lemma; preserve it in occurrence evidence without splitting the lemma. Choosing a citation and choosing a context-sensitive English sense remain separate.
10. Preserve lexical category features that change meaning: proper-name status, participle versus verbal noun, comparative/elative versus positive adjective, and collective/plural-only status. QAC does not encode every such distinction; do not infer a global elative rule from a spelling pattern. Use the finite negative gold constraints below where established, and mark unrepresented features unknown elsewhere.
11. Number/gender differences do not automatically prove a different lexeme, but neither do they authorize singularization or masculinization. A move from an attested plural/dual/feminine form to another citation requires an explicit entry/form relation plus approved citation policy. No suffix stripping. Retain QAC citation as source evidence when that relation is unresolved.

Passing these checks yields at most `compatible_candidate`. Promotion to `accepted` still requires an explicit record. This intentionally permits safe abstention while review infrastructure is developed.

## Field resolution, abstention and manual preservation

For an unresolved row, expose the QAC lemma as a **source-citation preview**, not a newly certified dictionary headword. Keep the lexical definition and plural unaccepted/empty; retain dictionary alternatives and raw contextual evidence separately. Use explicit statuses such as `source_citation_unverified`, `definition_unresolved`, `plural_unresolved`, and `review_required`. A blank unresolved plural means “unknown,” not “this lexeme has no plural.” Do not fill missing fields from the first rejected candidate merely to satisfy nonempty assertions.

An accepted entry may supply its supported citation. Accepted sense selection may supply lexical gloss text from those exact senses; no pooling across all retrieved entries, no fuzzy-English score as confidence, and no “QF fallback” in the accepted lexical-definition field. Even exact English string agreement cannot establish word/segment allocation or semantic scope by itself. Keep negation, agent/action, voice and argument distinctions. Alternative selected senses remain individually linked rather than silently merged.

Plural output requires the accepted lexical identity **and** an explicit chosen plural form linked to that identity/sense or an adjudicated entry-wide relation. Validate that it is plural, not dual, feminine singular, or a declensional artifact. Preserve its raw form and tags. Label source-attested dictionary supplement separately from a Qur'an-attested plural; the latter needs retained occurrence coordinates and morphological evidence. No automatic cross-entry union, maximum-three shortcut, or guessed “no useful plural.” Inherit/replace/suppress remain distinct review operations.

Read legacy manual decisions without changing their bytes or meanings. `Reviewed=True` is legacy evidence, not a fresh identity-bound approval. Show non-corrupt manual values as `legacy_manual_pending_confirmation` in a review preview if useful; never silently discard them, claim fresh acceptance, or let their presence approve unrelated automatic fields. Do not apply an old override to a different accepted dictionary identity without confirmation.

D06 integrity checks run regardless of Reviewed: reserved commands such as `:skip` in content, English text contaminated with Arabic fragments, malformed Arabic/template strings and suspicious duplicated final base letters raise field-specific reasons. Repeated letters are a review signal, not a deletion instruction. Preserve genuine shadda/gemination and original saved text. Known corrupt values remain available in the preserved legacy record but are quarantined from learner-facing candidate fields; source-citation preview may be shown with its own unresolved status. No automated one-letter deletion is approved. All 188 legacy accepted rows still require the plan's targeted confirmation before renewed acceptance.

## Whole-word evidence and context

Retain a coordinate-bound **raw word gloss** for every occurrence. It refers to the complete orthographic word and its affixes, not necessarily the lexical segment. A cleaned heuristic gloss may remain a distinctly labeled derived suggestion; it must never replace the raw gloss or be promoted as verified segment meaning. `None` is a real negative English string at the five established coordinates, not missing data.

Evidence review must expose all occurrences/tier distributions, including dissenting senses and negated/passive contexts. A cleanest-tier subset may rank previews but cannot discard the rest of the evidence. For multi-vocabulary words such as فِيمَا, mark segment allocation unresolved unless explicit segment evidence exists. One word gloss may be linked as context to multiple segments, but must not masquerade as independent definitions for each.

P06: use the established ordinary-stop/ayah boundaries as reproducible context windows, while labeling semantic adequacy unverified. Preserve every source annotation in display, including paired stops, no-stop and sakt signs; separating indexing from display must not erase them. Do not introduce new stop rules, choose one member of a paired stop as an independent mandatory boundary, or claim that the shortest stop span is a complete meaning. Prefer a broader approved/full-ayah preview when a recorded dependency requires it; do not fabricate a polished translation from slash-separated word glosses. D18 initial-shadda comparison normalization affects ranking keys only and preserves all source display marks. Text selection remains offline; audio availability cannot certify semantic suitability.

## Evidence-backed gold expectations

These are regression oracles for rejecting the documented wrong association and preserving uncertainty. They are not blanket replacement definitions. QAC forms are source previews; retaining them does not settle the eventual pedagogical citation.

| ID / source evidence | Required outcome |
| --- | --- |
| `qaAnit`, قَانِت, ACT PCPL; 2:116:14:1 | Reject قُنَّة and its dual قُنَّتَيْن as this identity; no summit sense or قُنَن/قِنَان/قُنُون plurals. |
| ``kita`biY``, كِتَٰبِى; 27:28:2:2 | Reject كُتُبِيّ bookseller and كُتُبِيُّون. “My letter” is whole-word contextual evidence; do not automatically merge its ID into another book/letter lemma. |
| ``wa`liday``, وَٰلِدَي; 14:41:4:3 | Reject وَلَد child entry reached through وَلَدَيْ. Do not strip the dual ending to invent a singular citation. |
| `Hunayon`, حُنَيْن, PN; 9:25:8:1 | Reject حَنِين nostalgia/craving common noun. Keep proper-name identity; unknown proper-name dictionary entry means abstain. |
| ``Eimora`n``, عِمْرَٰن, PN; 3:33:9:1 | Reject عُمْرَان common-noun/dual-life route; the separate local عِمْرَان name entry is a compatible candidate, not permission to accept all senses of every عمران entry. |
| `yasotaEotibu`, يَسْتَعْتِبُ, form X; 16:84:14:1 and 41:24:7 | Reject عَتَبَ form I, including a QuranMorph-derived dictionary route. Preserve form X and active/passive occurrence evidence; no guessed replacement citation. |
| `>aTohar`, أَطْهَر; 2:232:28:2 | Reject طَاهِر as a replacement that loses the established comparative reading. Do not conflate with unrelated verb-form entries on the same unvocalized أطهر page. |
| ``mula`qiy``, مُلَٰقِي, ACT PCPL form III; 62:8:8:1 | Reject مُلْقًى, passive participle of أَلْقَى form IV, and its plurals. |
| `muxal~afuwn`, مُخَلَّفُون, PASS PCPL form II; 9:81:2:2 | Reject active مُخَلِّفٌ promotion. Keep passive identity; no automatic plural stripping. |
| `m~ugoraquwn`, مُّغْرَقُون, PASS PCPL form IV; 11:37:11:1 | Reject active مُغْرِقٌ promotion. Initial recitational shadda does not justify changing the internal vowel. |
| ``xa`liq``, خَٰلِق, ACT PCPL; 6:102:8:1 | Reject creation/verbal-noun خَلْق identity and أَخْلَاق/خِلَق/خُلْقَان plurals. “Creator” and “creation” must not count as semantic agreement. Local خَالِق noun/adj entries are distinct compatible alternatives pending selection. |
| `galoY`, غَلْى; 44:46:1:2 | Reject shackle غُلّ route and أَغْلَال association. Retain boiling/verbal-noun evidence separately; no plural is certified by this test. |
| `xizoY`, خِزْى; 2:85:35:1 | Reject silk خَزّ route and خُزُوز association; preserve disgrace evidence. |
| `labiva`, لَبِثَ, 30 occurrences | Expose all 30 occurrences; a single “and not he delayed” clean-tier gloss cannot become an accepted lexical definition or erase other evidence. |
| `walada`, وَلَدَ, 9 occurrences | Preserve active/passive occurrence distinction. “He was born; Allah has begotten” remains contextual evidence, not an accepted standalone lexical definition. |
| Synthetic “to lie” / “to live” | Neither character resemblance nor the old ≈0.988 score approves semantic equivalence. |
| `m~u&oSadap`, ``muta$a`kisuwn``, `m~usotaTar`, `s~aAhirap` legacy anomalies | Preserve original decisions; flag/quarantine doubled final base-letter headwords, and contaminated English for `s~aAhirap`; never trim automatically or bypass because Reviewed is true. |
| `rijoz` legacy plural `:skip` | Preserve original decision, quarantine command content, do not interpret it as a valid Arabic plural or silently migrate it into suppression. |

Positive structural fixture: synthetic accepted identity for vocalized كِتَاب with a uniquely bound `book` sense and explicit كُتُب plural relation can return those fields; an unrelated كُتَّاب entry, its writer/school senses or كَتَاتِيب forms must never leak in. The actual snapshot contains these separate entries, but this fixture does not constitute a new production acceptance. A second positive fixture should preserve a supported broken plural verbatim and distinguish dictionary supplement from Qur'anic attestation.

## Implementation and acceptance boundary

Approved now: candidate assessment, complete provenance, evidence-bound field selection, abstention, legacy integrity quarantine, raw/contextual gloss separation, the negative gold expectations above and isolated tests. No finite production replacement or semantic override is approved by this document. A future proposed override must carry exact entry/sense/form evidence and undergo separate adjudication.

Minimum tests: each named wrong association cannot reach an accepted field; two same-spelling entries remain distinct; roots/derived forms/participle voice and proper-name collisions reject; unknown morphology abstains; no accepted record means no accepted definition/plural; stale/unresolved/foreign entry references fail; competing entries cannot contribute plurals; literal `None` survives; multi-segment glosses stay word-level; corrupted Reviewed manual content remains preserved but quarantined. Unchanged manual evidence is not deleted, and pure rank/template/notice changes do not invalidate lexical acceptance by themselves.

Completion of these engineering checks demonstrates that the candidate no longer silently promotes the tested unsupported associations. Expert lexical review, field-specific approval fingerprints, durable review migration, full example/audio acceptance, import behavior and release rights remain separate gates.
