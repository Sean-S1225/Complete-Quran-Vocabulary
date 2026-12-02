"""Behavior-preserving notebook 04 lexical finalization.

Source map: 04 c1 input indexing/whole words/audio paths; c3 scalar helpers;
c5–13 manual joins, headwords, definitions, plurals and QA; c17–19 display,
location tags and final table. Context/ranking are in context.legacy (c4/14–16).
No notebook runtime, implicit input read, writer, media session or package build
is invoked here. Legacy lexical defects remain deliberately characterized;
corrected callers replace whole stages through explicit strategy arguments.
"""
from __future__ import annotations
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urljoin
import html
import math
import re
import unicodedata
import pandas as pd

AUDIO_BASE_URL = "https://audio.qurancdn.com/"
KEY = ["Surah", "Ayah", "Word"]
def is_blank(value):
    if value is None:
        return True

    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass

    return (
        isinstance(value, str)
        and value.strip() == ""
    )

def as_bool(value):
    if isinstance(value, bool):
        return value

    if is_blank(value):
        return False

    return (
        str(value)
        .strip()
        .lower()
        in {
            "true",
            "1",
            "yes",
            "y",
        }
    )

def ensure_list(value):
    if isinstance(value, list):
        return value

    if isinstance(value, tuple):
        return list(value)

    if isinstance(value, set):
        return list(value)

    if is_blank(value):
        return []

    return [value]

def contains_arabic(text):
    if not isinstance(text, str):
        return False

    return any(
        "\u0600" <= char <= "\u06ff"
        for char in text
    )

def display_list(value, separator="، "):
    values = ensure_list(value)

    return separator.join(
        str(item)
        for item in values
        if not is_blank(item)
    )

def display_scalar_or_list(value):
    if isinstance(
        value,
        (list, tuple, set)
    ):
        return display_list(value)

    if is_blank(value):
        return ""

    return str(value)

ENGLISH_STOPWORDS = {
    "a",
    "an",
    "the",
    "to",
    "of",
    "and",
    "or",
    "be",
    "is",
    "are",
    "was",
    "were",
    "one",
    "someone",
    "something",
}

CONTENT_POS = {
    "V",
    "N",
    "ADJ",
    "PN",
}

FINAL_CASE_DIACRITICS = (
    "\u064b"  # fathatan
    "\u064c"  # dammatan
    "\u064d"  # kasratan
    "\u064e"  # fatha
    "\u064f"  # damma
    "\u0650"  # kasra
)


# Notebook 04 c6 helpers.
def canonical_arabic_form(entry):
    """
    Return Wiktionary's canonical vocalized Arabic form
    when available, otherwise its page word.
    """
    if not isinstance(entry, dict):
        return None

    for form_data in entry.get(
        "forms",
        []
    ):
        form = form_data.get("form")

        tags = set(
            form_data.get(
                "tags",
                []
            )
        )

        if (
            "canonical" in tags
            and contains_arabic(form)
        ):
            return form

    word = entry.get("word")

    if contains_arabic(word):
        return word

    return None

def unique_candidate_headword(candidates):
    """
    If every POS-compatible Wiktionary candidate
    resolves to one canonical Arabic headword,
    return it.
    """
    if not isinstance(
        candidates,
        list
    ):
        return None

    headwords = set()

    for candidate in candidates:
        if not isinstance(
            candidate,
            dict
        ):
            continue

        entry = candidate.get(
            "entry",
            candidate
        )

        headword = (
            canonical_arabic_form(
                entry
            )
        )

        if headword:
            headwords.add(
                headword
            )

    if len(headwords) == 1:
        return next(
            iter(headwords)
        )

    return None


# Notebook 04 c7 helpers.
def choose_headword(row):
    # 1. Manual decision
    if (
        row["Reviewed"]
        and not is_blank(
            row["Manual Headword"]
        )
    ):
        return (
            row["Manual Headword"].strip(),
            "Manual",
        )

    # 2. Wiktionary
    wiktionary_headword = row[
        "Wiktionary Headword Candidate"
    ]

    if not is_blank(
        wiktionary_headword
    ):
        return (
            wiktionary_headword,
            "Wiktionary",
        )

    # 3. QuranMorph
    quranmorph_forms = ensure_list(
        row.get(
            "QuranMorphMatchForms",
            []
        )
    )

    if len(quranmorph_forms) == 1:
        return (
            quranmorph_forms[0],
            "QuranMorph",
        )

    # 4. QAC
    qac_lemma = row.get(
        "QAC Lemma",
        row.get("Lemma")
    )

    return (
        qac_lemma,
        "QAC",
    )


# Notebook 04 c8 helpers.
def extract_wiktionary_glosses(
    candidates
):
    """
    Extract dictionary glosses from the
    POS-compatible Kaikki/Wiktionary entries.

    Inflection-only / form-of senses are skipped
    where identifiable.
    """
    results = []

    if not isinstance(
        candidates,
        list
    ):
        return results

    for candidate in candidates:
        if not isinstance(
            candidate,
            dict
        ):
            continue

        entry = candidate.get(
            "entry",
            candidate
        )

        if not isinstance(
            entry,
            dict
        ):
            continue

        for sense in entry.get(
            "senses",
            []
        ):
            if not isinstance(
                sense,
                dict
            ):
                continue

            # Avoid a pure inflection/form-of definition
            # when possible.
            if sense.get("form_of"):
                continue

            tags = set(
                sense.get(
                    "tags",
                    []
                )
            )

            if (
                "form-of" in tags
                or "inflection-template"
                in tags
            ):
                continue

            for gloss in sense.get(
                "glosses",
                []
            ):
                if (
                    isinstance(gloss, str)
                    and gloss.strip()
                ):
                    results.append(
                        gloss.strip()
                    )

    # Deduplicate while preserving order.
    return list(
        dict.fromkeys(results)
    )


# Notebook 04 c9 helpers.
def is_function_lexeme(row):
    """
    Treat particles, conjunctions, pronouns, demonstratives,
    relatives, certainty particles, negatives, etc. as
    grammatical/function lexemes.

    For these, Qur'anic gloss evidence is safer than an
    unrestricted Wiktionary lookup.
    """
    pos = set(
        ensure_list(
            row.get("POS")
        )
    )

    if not pos:
        return False

    return not bool(
        pos & CONTENT_POS
    )

def top_qf_glosses(
    evidence,
    limit=3,
):
    """
    Return a small set of common Qur'anic glosses rather than
    pretending there must be exactly one English translation.
    """
    items = evidence_items(
        evidence
    )

    if not items:
        return []

    try:
        items = sorted(
            items,
            key=lambda item: item[1],
            reverse=True,
        )
    except TypeError:
        pass

    results = []
    seen = set()

    for gloss, count in items:
        if not isinstance(gloss, str):
            continue

        gloss = gloss.strip()

        if not gloss:
            continue

        key = normalize_english(
            gloss
        )

        if key in seen:
            continue

        seen.add(key)
        results.append(gloss)

        if len(results) >= limit:
            break

    return results

def normalize_english(text):
    if not isinstance(
        text,
        str
    ):
        return ""

    text = text.lower()

    text = re.sub(
        r"[^a-z0-9\s'-]",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    ).strip()

    return text

def english_tokens(text):
    return {
        token
        for token in
        normalize_english(
            text
        ).split()
        if token not in
        ENGLISH_STOPWORDS
    }

def evidence_items(value):
    """
    Return (gloss, frequency) pairs from Definition Evidence.
    """
    if isinstance(
        value,
        Counter
    ):
        return list(
            value.items()
        )

    if isinstance(
        value,
        dict
    ):
        return list(
            value.items()
        )

    if isinstance(
        value,
        str
    ) and value.strip():
        return [
            (value, 1)
        ]

    return []

def fuzzy_token_match(
    token_a,
    token_b,
):
    if token_a == token_b:
        return True

    return (
        SequenceMatcher(
            None,
            token_a,
            token_b,
        ).ratio()
        >= 0.78
    )

def definition_support(
    dictionary_gloss,
    quran_gloss,
):
    """
    Measure whether a dictionary gloss is actually supported by
    the Qur'anic gloss.

    Precision matters heavily here:
        'day' vs 'day'             -> strong
        'Judgment Day' vs 'day'    -> penalized
    """
    dictionary_tokens = list(
        english_tokens(
            dictionary_gloss
        )
    )

    quran_tokens = list(
        english_tokens(
            quran_gloss
        )
    )

    if (
        not dictionary_tokens
        or not quran_tokens
    ):
        return {
            "score": 0.0,
            "precision": 0.0,
        }

    matched_dictionary = 0
    matched_quran = 0

    for dictionary_token in dictionary_tokens:
        if any(
            fuzzy_token_match(
                dictionary_token,
                quran_token,
            )
            for quran_token
            in quran_tokens
        ):
            matched_dictionary += 1

    for quran_token in quran_tokens:
        if any(
            fuzzy_token_match(
                quran_token,
                dictionary_token,
            )
            for dictionary_token
            in dictionary_tokens
        ):
            matched_quran += 1

    precision = (
        matched_dictionary
        / len(dictionary_tokens)
    )

    recall = (
        matched_quran
        / len(quran_tokens)
    )

    sequence = SequenceMatcher(
        None,
        normalize_english(
            dictionary_gloss
        ),
        normalize_english(
            quran_gloss
        ),
    ).ratio()

    score = (
        0.60 * precision
        + 0.25 * recall
        + 0.15 * sequence
    )

    return {
        "score": score,
        "precision": precision,
    }

def score_definition(
    definition,
    evidence
):
    items = evidence_items(
        evidence
    )

    if not items:
        return None

    best_score = 0.0

    for quran_gloss, count in items:
        score = gloss_similarity(
            definition,
            quran_gloss,
        )

        # Tiny preference for meanings supported
        # by more QF occurrences.
        try:
            frequency_bonus = (
                1
                + 0.03
                * math.log1p(
                    float(count)
                )
            )
        except (
            TypeError,
            ValueError,
        ):
            frequency_bonus = 1

        best_score = max(
            best_score,
            score
            * frequency_bonus,
        )

    return best_score


# Notebook 04 c10 helpers.
def most_common_definition_evidence(
    evidence
):
    items = evidence_items(
        evidence
    )

    if not items:
        return None

    try:
        items = sorted(
            items,
            key=lambda item:
                item[1],
            reverse=True,
        )
    except TypeError:
        pass

    return items[0][0]

def choose_definition(row):
    # --------------------------------------------------
    # 1. Manual review always wins
    # --------------------------------------------------

    if (
        row["Reviewed"]
        and not is_blank(
            row["Manual Definition"]
        )
    ):
        return (
            row["Manual Definition"].strip(),
            "Manual",
            1.0,
        )

    qf_glosses = top_qf_glosses(
        row.get(
            "Definition Evidence"
        ),
        limit=3,
    )

    # --------------------------------------------------
    # 2. Function words:
    #    Qur'anic usage is more trustworthy than our
    #    Wiktionary matching for these.
    # --------------------------------------------------

    if is_function_lexeme(row):
        if qf_glosses:
            return (
                "; ".join(
                    qf_glosses[:2]
                ),
                "Quran Foundation",
                None,
            )

    # --------------------------------------------------
    # 3. Content words:
    #    Accept Wiktionary meanings only when the
    #    Qur'anic evidence actually supports them.
    # --------------------------------------------------

    dictionary_candidates = ensure_list(
        row.get(
            "Wiktionary Definition Candidates"
        )
    )

    supported = []

    for candidate in dictionary_candidates:
        best_support = None

        for quran_gloss in qf_glosses:
            support = definition_support(
                candidate,
                quran_gloss,
            )

            if (
                best_support is None
                or support["score"]
                > best_support["score"]
            ):
                best_support = support

        if best_support is None:
            continue

        # Require most of the dictionary meaning itself
        # to be supported by the Qur'anic gloss.
        if (
            best_support["precision"] >= 0.75
            and best_support["score"] >= 0.45
        ):
            supported.append(
                (
                    candidate,
                    best_support["score"],
                )
            )

    if supported:
        supported.sort(
            key=lambda item: (
                -item[1],
                len(item[0]),
            )
        )

        best_score = supported[0][1]

        # Allow several genuinely supported senses,
        # but don't become exhaustive.
        selected = []

        for definition, score in supported:
            if score < best_score - 0.10:
                continue

            if definition not in selected:
                selected.append(
                    definition
                )

            if len(selected) == 3:
                break

        return (
            "; ".join(selected),
            "Wiktionary + Quran Foundation",
            best_score,
        )

    # --------------------------------------------------
    # 4. Qur'anic fallback
    # --------------------------------------------------

    if qf_glosses:
        return (
            "; ".join(
                qf_glosses[:2]
            ),
            "Quran Foundation",
            None,
        )

    # --------------------------------------------------
    # 5. Last-resort Wiktionary fallback
    # --------------------------------------------------

    if dictionary_candidates:
        return (
            dictionary_candidates[0],
            "Wiktionary fallback",
            None,
        )

    return (
        "",
        "Missing",
        None,
    )


# Notebook 04 c11 helpers.
def strip_final_case_ending(
    text
):
    if not isinstance(
        text,
        str
    ):
        return text

    return re.sub(
        f"[{FINAL_CASE_DIACRITICS}]+$",
        "",
        text,
    )

def extract_plural_candidates(
    candidates
):
    plurals = []

    if not isinstance(
        candidates,
        list
    ):
        return plurals

    for candidate in candidates:
        if not isinstance(
            candidate,
            dict
        ):
            continue

        entry = candidate.get(
            "entry",
            candidate
        )

        if not isinstance(
            entry,
            dict
        ):
            continue

        for form_data in entry.get(
            "forms",
            []
        ):
            if not isinstance(
                form_data,
                dict
            ):
                continue

            form = form_data.get(
                "form"
            )

            tags = set(
                form_data.get(
                    "tags",
                    []
                )
            )

            if (
                "plural" not in tags
                or not contains_arabic(
                    form
                )
            ):
                continue

            # Avoid inflected case/state variants
            # when Wiktionary identifies them.
            if tags & {
                "accusative",
                "genitive",
                "construct",
                "definite",
                "indefinite",
                "oblique",
            }:
                continue

            form = (
                strip_final_case_ending(
                    form
                )
            )

            if form:
                plurals.append(
                    form
                )

    return list(
        dict.fromkeys(
            plurals
        )
    )


# Notebook 04 c12 helpers.
def choose_plural(row):
    # 1. Manual
    if (
        row["Reviewed"]
        and not is_blank(
            row[
                "Manual Plural"
            ]
        )
    ):
        return (
            row[
                "Manual Plural"
            ].strip(),
            "Manual",
        )

    # Only automatically add plural morphology
    # to lexical categories where it is useful.
    pos = set(
        ensure_list(
            row.get("POS")
        )
    )

    if not (
        pos
        & {
            "N",
            "ADJ",
        }
    ):
        return (
            "",
            "Not applicable",
        )

    candidates = ensure_list(
        row[
            "Wiktionary Plural Candidates"
        ]
    )

    if not candidates:
        return (
            "",
            "None found",
        )

    # Multiple genuine plurals are okay.
    # Keep at most three automatically.
    if len(candidates) <= 3:
        return (
            " / ".join(
                candidates
            ),
            "Wiktionary",
        )

    return (
        "",
        "Ambiguous",
    )


# Notebook 04 c13 helpers.
def needs_review(row):
    # Anything manually reviewed is accepted.
    if row["Reviewed"]:
        return False

    if is_blank(
        row["Headword"]
    ):
        return True

    if is_blank(
        row["Definition"]
    ):
        return True

    # Anything that failed normal Wiktionary matching
    # and has not been manually reviewed remains flagged.
    if (
        row.get(
            "Wiktionary Match Status"
        )
        != "matched"
    ):
        return True

    score = row[
        "Definition Match Score"
    ]

    if (
        not is_blank(score)
        and score is not None
    ):
        try:
            if float(score) < 0.15:
                return True
        except (
            TypeError,
            ValueError,
        ):
            pass

    return False


# Notebook 04 c18 helpers.
def unique_location_numbers(series):
    values = []

    for value in series:
        if is_blank(value):
            continue

        try:
            number = int(value)
        except (
            TypeError,
            ValueError,
        ):
            continue

        values.append(number)

    return sorted(
        set(values)
    )

def make_tags(row):
    tags = [
        "CompleteQuranVocabulary"
    ]

    for surah in ensure_list(
        row.get("Surahs")
    ):
        try:
            tags.append(
                f"Quran::Surah::{int(surah):03d}"
            )
        except (
            TypeError,
            ValueError,
        ):
            pass

    for juz in ensure_list(
        row.get("Juzs")
    ):
        try:
            tags.append(
                f"Quran::Juz::{int(juz):02d}"
            )
        except (
            TypeError,
            ValueError,
        ):
            pass

    for hizb in ensure_list(
        row.get("Hizbs")
    ):
        try:
            tags.append(
                f"Quran::Hizb::{int(hizb):03d}"
            )
        except (
            TypeError,
            ValueError,
        ):
            pass

    for rub in ensure_list(
        row.get("Rubs")
    ):
        try:
            tags.append(
                f"Quran::Rub::{int(rub):03d}"
            )
        except (
            TypeError,
            ValueError,
        ):
            pass

    if row["Reviewed"]:
        tags.append(
            "Source::ManualReview"
        )

    if row["Auto QA Flag"]:
        tags.append(
            "NeedsReview"
        )

    return list(
        dict.fromkeys(tags)
    )


def quranmorph_words_legacy(quranmorph_df):
    'Return notebook c1 whole-word table from explicit raw QuranMorph columns.'
    quranmorph_words = quranmorph_df[
        ["surah_number", "verse_number", "word_position", "word"]
    ].copy().rename(columns={
        "surah_number": "Surah", "verse_number": "Ayah",
        "word_position": "Word", "word": "Quranic Word",
    })
    for column in KEY:
        quranmorph_words[column] = pd.to_numeric(quranmorph_words[column], errors="raise").astype(int)
    assert not quranmorph_words.duplicated(KEY).any()
    return quranmorph_words

def make_word_audio_path(row):
    return (
        f"wbw/"
        f"{int(row['Surah']):03d}_"
        f"{int(row['Ayah']):03d}_"
        f"{int(row['Word']):03d}.mp3"
    )


def prepare_inputs_legacy(vocabulary, occurrences, manual_df, quranmorph_df):
    'Normalize explicit notebook inputs without changing their lexical semantics.'
    vocabulary = vocabulary.copy(deep=True)
    vocabulary_occurrences = occurrences.copy(deep=True)
    manual_review = manual_df.copy(deep=True)
    if "Vocabulary ID" in vocabulary.columns:
        vocabulary = vocabulary.set_index("Vocabulary ID")
    vocabulary.index.name = "Vocabulary ID"
    if "Vocabulary ID" in manual_review.columns:
        manual_review = manual_review.set_index("Vocabulary ID")
    manual_review.index.name = "Vocabulary ID"
    key = KEY
    quranmorph_words = quranmorph_words_legacy(quranmorph_df)
    vocabulary_occurrences = (
        vocabulary_occurrences
        .drop(
            columns=[
                "Quranic Word",
                "Audio",
            ],
            errors="ignore",
        )
        .merge(
            quranmorph_words,
            on=key,
            how="left",
            validate="many_to_one",
        )
    )
    missing_quranic_words = (
        vocabulary_occurrences[
            "Quranic Word"
        ]
        .astype(str)
        .str.strip()
        .eq("")
        .sum()
    )
    assert missing_quranic_words == 0, (
        "Some vocabulary occurrences could not be matched "
        "to a complete Qur'anic word."
    )
    vocabulary_occurrences[
        "Audio"
    ] = (
        vocabulary_occurrences.apply(
            make_word_audio_path,
            axis=1,
        )
    )
    assert vocabulary.index.is_unique
    assert manual_review.index.is_unique
    assert (
        vocabulary_occurrences[
            "Vocabulary ID"
        ].nunique()
        == len(vocabulary)
    )
    return vocabulary, vocabulary_occurrences, manual_review


def finalize_lexical_legacy(vocabulary, manual_df):
    'Apply unchanged c5–13 lexical decisions to indexed evidence and manual frames.'
    vocabulary = vocabulary.copy(deep=True)
    manual_review = manual_df.copy(deep=True)
    if "Vocabulary ID" in manual_review.columns:
        manual_review = manual_review.set_index("Vocabulary ID")
    # Notebook 04 c5.
    manual_columns = [
        "Manual Headword",
        "Manual Plural",
        "Manual Definition",
        "Manual Notes",
        "Reviewed",
    ]

    missing_manual_columns = (
        set(manual_columns)
        - set(manual_review.columns)
    )

    assert not missing_manual_columns, (
        "Missing manual-review columns: "
        f"{missing_manual_columns}"
    )

    work = vocabulary.copy()

    work = work.join(
        manual_review[
            manual_columns
        ],
        how="left",
    )

    work["Reviewed"] = (
        work["Reviewed"]
        .apply(as_bool)
    )

    # Notebook 04 c6.
    work[
        "Wiktionary Headword Candidate"
    ] = (
        work[
            "Wiktionary POS Candidates"
        ]
        .apply(
            unique_candidate_headword
        )
    )

    # Notebook 04 c7.
    headword_results = work.apply(
        choose_headword,
        axis=1,
        result_type="expand",
    )

    headword_results.columns = [
        "Headword",
        "Headword Source",
    ]

    work[
        [
            "Headword",
            "Headword Source",
        ]
    ] = headword_results

    assert not work[
        "Headword"
    ].apply(is_blank).any()

    # Notebook 04 c8.
    work[
        "Wiktionary Definition Candidates"
    ] = (
        work[
            "Wiktionary POS Candidates"
        ]
        .apply(
            extract_wiktionary_glosses
        )
    )

    # Notebook 04 c9.
    # Notebook 04 c10.
    definition_results = work.apply(
        choose_definition,
        axis=1,
        result_type="expand",
    )

    definition_results.columns = [
        "Definition",
        "Definition Source",
        "Definition Match Score",
    ]

    work[
        [
            "Definition",
            "Definition Source",
            "Definition Match Score",
        ]
    ] = definition_results

    # Notebook 04 c11.
    work[
        "Wiktionary Plural Candidates"
    ] = (
        work[
            "Wiktionary POS Candidates"
        ]
        .apply(
            extract_plural_candidates
        )
    )

    # Notebook 04 c12.
    plural_results = work.apply(
        choose_plural,
        axis=1,
        result_type="expand",
    )

    plural_results.columns = [
        "Plural",
        "Plural Source",
    ]

    work[
        [
            "Plural",
            "Plural Source",
        ]
    ] = plural_results

    # Notebook 04 c13.
    work["Auto QA Flag"] = (
        work.apply(
            needs_review,
            axis=1,
        )
    )

    return work


def finish_legacy(work, occurrences):
    'Apply unchanged c17–19 displays/tags and assemble the final CSV-schema table.'
    work = work.copy(deep=True)
    vocabulary_occurrences = occurrences
    work["POS Display"] = (
        work["POS"]
        .apply(
            lambda value:
                ", ".join(
                    str(item)
                    for item in
                    ensure_list(value)
                )
        )
    )

    work["Observed Forms Display"] = (
        work["ObservedForms"]
        .apply(
            lambda value:
                "، ".join(
                    str(item)
                    for item in
                    ensure_list(value)
                )
        )
    )

    work["Root Display"] = (
        work["Root"]
        .apply(
            display_scalar_or_list
        )
    )

    required_location_columns = {
        "Hizb",
        "Rub el Hizb",
    }

    missing_location_columns = (
        required_location_columns
        - set(
            vocabulary_occurrences.columns
        )
    )

    assert not missing_location_columns, (
        "Missing occurrence-level Qur'an location columns: "
        f"{sorted(missing_location_columns)}"
    )

    location_metadata = (
        vocabulary_occurrences
        .groupby(
            "Vocabulary ID"
        )
        .agg(
            Hizbs=(
                "Hizb",
                unique_location_numbers,
            ),
            Rubs=(
                "Rub el Hizb",
                unique_location_numbers,
            ),
        )
    )

    work = (
        work
        .drop(
            columns=[
                "Hizbs",
                "Rubs",
            ],
            errors="ignore",
        )
        .join(
            location_metadata,
            how="left",
        )
    )

    work["Anki Tags"] = (
        work.apply(
            make_tags,
            axis=1,
        )
    )

    assert (
        work["Hizbs"]
        .apply(
            lambda values:
                all(
                    1 <= int(value) <= 60
                    for value
                    in ensure_list(values)
                )
        )
        .all()
    )

    assert (
        work["Rubs"]
        .apply(
            lambda values:
                all(
                    1 <= int(value) <= 240
                    for value
                    in ensure_list(values)
                )
        )
        .all()
    )

    final_lexicon = pd.DataFrame(
        index=work.index
    )

    final_lexicon[
        "Headword"
    ] = work["Headword"]

    final_lexicon[
        "Plural"
    ] = work["Plural"]

    final_lexicon[
        "Definition"
    ] = work["Definition"]

    final_lexicon[
        "Root"
    ] = work["Root Display"]

    final_lexicon[
        "POS"
    ] = work["POS Display"]

    final_lexicon[
        "Frequency"
    ] = work["Frequency"]

    final_lexicon[
        "Frequency Rank"
    ] = work["Frequency Rank"]

    final_lexicon[
        "Quranic Form"
    ] = work["Quranic Word"]

    final_lexicon[
        "Lexical Occurrence"
    ] = work["Lexical Occurrence"]

    final_lexicon[
        "Occurrence Gloss"
    ] = work["Occurrence Gloss"]

    final_lexicon[
        "Waqf Word Count"
    ] = work["Waqf Word Count"]

    final_lexicon[
        "Context Before Arabic"
    ] = work["Context Before Arabic"]

    final_lexicon[
        "Context Target Arabic"
    ] = work["Context Target Arabic"]

    final_lexicon[
        "Context After Arabic"
    ] = work["Context After Arabic"]

    final_lexicon[
        "Context English"
    ] = work["Context English"]

    final_lexicon[
        "Example Reference"
    ] = work["Example Reference"]

    final_lexicon[
        "Example Surah"
    ] = work["Example Surah"]

    final_lexicon[
        "Example Ayah"
    ] = work["Example Ayah"]

    final_lexicon[
        "Example Word"
    ] = work["Example Word"]

    final_lexicon[
        "Example Segment"
    ] = work["Example Segment"]

    final_lexicon[
        "Audio Available"
    ] = work["Audio Available"]

    final_lexicon[
        "Audio Path"
    ] = work["Audio Path"]

    final_lexicon[
        "Audio URL"
    ] = work["Audio URL"]

    final_lexicon[
        "Observed Forms"
    ] = work[
        "Observed Forms Display"
    ]

    final_lexicon[
        "Headword Source"
    ] = work[
        "Headword Source"
    ]

    final_lexicon[
        "Definition Source"
    ] = work[
        "Definition Source"
    ]

    final_lexicon[
        "Definition Match Score"
    ] = work[
        "Definition Match Score"
    ]

    final_lexicon[
        "Plural Source"
    ] = work[
        "Plural Source"
    ]

    final_lexicon[
        "Auto QA Flag"
    ] = work[
        "Auto QA Flag"
    ]

    final_lexicon[
        "Manual Notes"
    ] = work[
        "Manual Notes"
    ]

    final_lexicon[
        "Tags"
    ] = work[
        "Anki Tags"
    ].apply(
        lambda tags:
            " ".join(tags)
    )

    final_lexicon = (
        final_lexicon
        .sort_values(
            "Frequency Rank"
        )
    )

    return work, final_lexicon


def finalize_legacy(
    vocabulary, occurrences, manual_df, quranmorph_df, qf_df, tanzil_path,
    *, lexical_strategy=None, context_strategy=None, selection_strategy=None,
):
    """Run offline 04 stages; return work, final table, occurrences, context map.

    Hooks use signatures lexical(vocabulary, manual),
    context(occurrences, raw_quranmorph, qf, tanzil_path) -> (occurrences, map),
    and selection(work, occurrences) -> work. Explicit strategy replacement
    keeps intentional corrections separate from behavior-preserving defaults.
    """
    from quran_vocab.context.legacy import build_context_legacy, select_examples_legacy

    vocabulary, enriched, manual = prepare_inputs_legacy(
        vocabulary, occurrences, manual_df, quranmorph_df,
    )
    enriched, context_map = (context_strategy or build_context_legacy)(
        enriched, quranmorph_df, qf_df, Path(tanzil_path),
    )
    work = (lexical_strategy or finalize_lexical_legacy)(vocabulary, manual)
    work = (selection_strategy or select_examples_legacy)(work, enriched)
    work, final_lexicon = finish_legacy(work, enriched)
    return work, final_lexicon, enriched, context_map
