"""Notebook 04 c4 and c14–16 context/ranking extraction.

c4 pause splitting retains its historical annotation-dropping behavior. c14
retains pre-NFC madda ordering; c15 retains preference filtering. Corrected
implementations are explicit strategies, never implicit changes to these defaults.
Only build_context_legacy reads a file, at its explicit Tanzil path. No network.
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
from quran_vocab.finalize.legacy import (
    is_blank, ensure_list, quranmorph_words_legacy,
)
WAQF_CONTINUE_PREFERRED = "\u06D6"

WAQF_STOP_PREFERRED = "\u06D7"

WAQF_REQUIRED = "\u06D8"

WAQF_NO_STOP = "\u06D9"

WAQF_PERMISSIBLE = "\u06DA"

WAQF_INTERCHANGEABLE = "\u06DB"

VALID_WAQF_BOUNDARIES = {
    WAQF_CONTINUE_PREFERRED,
    WAQF_STOP_PREFERRED,
    WAQF_REQUIRED,
    WAQF_PERMISSIBLE,
}

ALL_WAQF_SIGNS = {
    WAQF_CONTINUE_PREFERRED,
    WAQF_STOP_PREFERRED,
    WAQF_REQUIRED,
    WAQF_NO_STOP,
    WAQF_PERMISSIBLE,
    WAQF_INTERCHANGEABLE,
}

OTHER_QURAN_SIGNS = {
    "\u06DC",  # ۜ small high seen / sakt annotation
    "\u06DE",  # ۞ rub el hizb
    "\u06E9",  # ۩ sajdah
}

TANZIL_WORD_MERGES = {
    (2, 181): [
        ("بَعْدَ", "مَا"),
    ],
    (8, 6): [
        ("بَعْدَ", "مَا"),
    ],
    (13, 37): [
        ("بَعْدَ", "مَا"),
    ],
    (37, 130): [
        ("إِلْ", "يَاسِينَ"),
    ],
}

def boundary_compare_key(text):
    """
    Arabic comparison key used only to locate the explicit
    word-boundary overrides above.

    Removes vocalization/Qur'anic marks while preserving letters.
    """
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize(
        "NFD",
        text,
    )

    text = (
        text
        .replace("ٱ", "ا")
        .replace("ى", "ي")
        .replace("ـ", "")
    )

    return "".join(
        char
        for char in text
        if (
            unicodedata.category(char) != "Mn"
            and char not in ALL_WAQF_SIGNS
            and char not in OTHER_QURAN_SIGNS
        )
    )

def apply_tanzil_word_merges(
    surah,
    ayah,
    words,
    boundary_after,
):
    """
    Apply the small set of audited Tanzil/QuranMorph word-boundary
    reconciliations while preserving the learner-facing Tanzil text.

    Also remaps pause-boundary positions after a merge.
    """
    rules = TANZIL_WORD_MERGES.get(
        (surah, ayah),
        [],
    )

    if not rules:
        return words, boundary_after

    current_words = list(words)
    current_boundaries = dict(boundary_after)

    for rule in rules:
        rule_keys = [
            boundary_compare_key(part)
            for part in rule
        ]

        match_start = None

        for start in range(
            0,
            len(current_words) - len(rule) + 1,
        ):
            candidate_keys = [
                boundary_compare_key(part)
                for part in current_words[
                    start:
                    start + len(rule)
                ]
            ]

            if candidate_keys == rule_keys:
                match_start = start
                break

        if match_start is None:
            raise RuntimeError(
                "Expected Tanzil word-boundary override was not found "
                f"at {surah}:{ayah}: {' | '.join(rule)}"
            )

        old_start_pos = match_start + 1
        old_end_pos = match_start + len(rule)

        # A valid pause boundary inside a word that QuranMorph treats
        # as one coordinate would be unsafe to collapse.
        internal_boundaries = [
            position
            for position in current_boundaries
            if old_start_pos <= position < old_end_pos
        ]

        if internal_boundaries:
            raise RuntimeError(
                "Cannot merge Tanzil words across a waqf boundary at "
                f"{surah}:{ayah}; positions {internal_boundaries}"
            )

        merged_display = " ".join(
            current_words[
                match_start:
                match_start + len(rule)
            ]
        )

        new_words = (
            current_words[:match_start]
            + [merged_display]
            + current_words[
                match_start + len(rule):
            ]
        )

        # Remap old 1-based word positions onto the new list.
        shift = len(rule) - 1
        new_boundaries = {}

        for old_position, mark in current_boundaries.items():
            if old_position < old_start_pos:
                new_position = old_position

            elif old_position <= old_end_pos:
                # A boundary after the final member becomes a boundary
                # after the newly merged display word.
                new_position = old_start_pos

            else:
                new_position = old_position - shift

            new_boundaries[
                new_position
            ] = mark

        current_words = new_words
        current_boundaries = new_boundaries

    return (
        current_words,
        current_boundaries,
    )

def load_tanzil_ayahs(path, quranmorph_words):
    """
    Return one row per ayah with columns:
        Surah, Ayah, Tanzil Text

    Supports both:
      1) plain Tanzil text: one ayah per line
      2) surah|ayah|text
    """
    raw_lines = path.read_text(
        encoding="utf-8"
    ).splitlines()

    lines = [
        line.strip()
        for line in raw_lines
        if (
            line.strip()
            and not line.lstrip().startswith("#")
        )
    ]

    pipe_pattern = re.compile(
        r"^(\d+)\|(\d+)\|(.*)$"
    )

    pipe_matches = [
        pipe_pattern.match(line)
        for line in lines
    ]

    if (
        lines
        and all(
            match is not None
            for match in pipe_matches
        )
    ):
        rows = [
            {
                "Surah": int(match.group(1)),
                "Ayah": int(match.group(2)),
                "Tanzil Text": match.group(3).strip(),
            }
            for match in pipe_matches
        ]

        result = pd.DataFrame(rows)

    else:
        ayah_keys = (
            quranmorph_words[
                ["Surah", "Ayah"]
            ]
            .drop_duplicates()
            .sort_values(
                ["Surah", "Ayah"]
            )
            .reset_index(drop=True)
        )

        if len(lines) != len(ayah_keys):
            raise ValueError(
                "Could not align quran-simple.txt to the Qur'an. "
                f"Found {len(lines)} text lines but expected "
                f"{len(ayah_keys)} ayahs. "
                "Use Tanzil plain text or surah|ayah|text format."
            )

        result = ayah_keys.copy()
        result["Tanzil Text"] = lines

    assert not result.duplicated(
        ["Surah", "Ayah"]
    ).any()

    return result

def split_tanzil_ayah(
    surah,
    ayah,
    text,
):
    """
    Parse one Tanzil ayah into lexical words and usable
    pause boundaries.

    Returns:
        words:
            list of lexical word strings

        boundary_after:
            {word_position: pause_mark}

    A boundary at the end of the ayah is always added.
    """
    tokens = text.split()

    # Tanzil's standard quran-simple file includes the basmala
    # at the beginning of the first ayah of most surahs.
    # QuranMorph/QF do not count those four words as part of
    # the ayah, so mirror Tanzil's own sample-code convention.
    if (
        ayah == 1
        and surah not in {1, 9}
    ):
        lexical_seen = 0
        cut_index = 0

        for token_index, token in enumerate(tokens):
            cleaned = "".join(
                char
                for char in token
                if (
                    char not in ALL_WAQF_SIGNS
                    and char not in OTHER_QURAN_SIGNS
                )
            )

            if cleaned:
                lexical_seen += 1

            if lexical_seen == 4:
                cut_index = token_index + 1
                break

        if lexical_seen == 4:
            tokens = tokens[cut_index:]

    words = []
    boundary_after = {}
    last_word_position = 0

    for token in tokens:
        marks = [
            char
            for char in token
            if char in ALL_WAQF_SIGNS
        ]

        cleaned = "".join(
            char
            for char in token
            if (
                char not in ALL_WAQF_SIGNS
                and char not in OTHER_QURAN_SIGNS
            )
        )

        if cleaned:
            words.append(cleaned)
            last_word_position = len(words)

        # A pause sign normally appears as a standalone token
        # after the preceding word, but this also handles an
        # attached sign if present.
        for mark in marks:
            if (
                mark in VALID_WAQF_BOUNDARIES
                and last_word_position > 0
            ):
                boundary_after[
                    last_word_position
                ] = mark

    if words:
        # Ayah end is always a valid context boundary.
        boundary_after.setdefault(
            len(words),
            "",
        )

    words, boundary_after = (
        apply_tanzil_word_merges(
            surah,
            ayah,
            words,
            boundary_after,
        )
    )

    return words, boundary_after

QURANIC_MADDA = "\u0653"

DAGGER_ALIF = "\u0670"

STANDARD_HARAKAT = {
    "\u064b",  # fathatan
    "\u064c",  # dammatan
    "\u064d",  # kasratan
    "\u064e",  # fatha
    "\u064f",  # damma
    "\u0650",  # kasra
    "\u0651",  # shadda
    "\u0652",  # sukun
}

def vocalized_compare_key(text):
    """
    Compare Qur'anic forms while preserving meaningful
    vowel information.

    Contextual final case/mood endings are ignored.
    """
    if not isinstance(text, str):
        return None

    text = text.replace(
        QURANIC_MADDA,
        "",
    )

    text = unicodedata.normalize(
        "NFC",
        text,
    )

    text = (
        text
        .replace("ٱ", "ا")
        .replace(DAGGER_ALIF, "ا")
        .replace("ـ", "")
    )

    # Remove Qur'anic annotation marks while preserving
    # ordinary Arabic harakat.
    text = "".join(
        char
        for char in text
        if (
            unicodedata.category(char)
            != "Mn"
            or char in STANDARD_HARAKAT
        )
    )

    # Initial shadda may result from recitational assimilation
    # rather than lexical morphology.
    if len(text) >= 2 and text[1] == "\u0651":
        text = text[0] + text[2:]

    # Ignore final case/mood vowel.
    text = re.sub(
        r"[\u064b\u064c\u064d\u064e\u064f\u0650\u0652]+$",
        "",
        text,
    )

    return text

def vocalized_similarity(
    a,
    b,
    *, compare_key=None,
):
    compare_key = compare_key or vocalized_compare_key
    a = compare_key(a)
    b = compare_key(b)

    if not a or not b:
        return 0.0

    return SequenceMatcher(
        None,
        a,
        b,
    ).ratio()

def arabic_compare_key(text):
    if not isinstance(
        text,
        str
    ):
        return None

    text = text.replace(
        QURANIC_MADDA,
        "",
    )

    text = unicodedata.normalize(
        "NFC",
        text,
    )

    text = (
        text
        .replace("آ", "ءا")
        .replace("أ", "ء")
        .replace("إ", "ء")
        .replace("ؤ", "ء")
        .replace("ئ", "ء")
        .replace("ٱ", "ا")
        .replace(DAGGER_ALIF, "ا")
        .replace("ـ", "")
    )

    text = "".join(
        char
        for char in text
        if unicodedata.category(
            char
        ) != "Mn"
    )

    # Relax final alif maqsurah / ya difference
    text = text.replace(
        "ى",
        "ي",
    )

    return text

def plural_keys(plural):
    if is_blank(plural):
        return set()

    pieces = re.split(
        r"\s*/\s*|\s*;\s*",
        str(plural),
    )

    return {
        key
        for piece in pieces
        if (
            key :=
            arabic_compare_key(
                piece
            )
        )
    }

def surface_identity_key(text):
    """
    Compare Arabic lexical spelling while ignoring Qur'anic
    orthographic marks and contextual vowel endings.

    This is stricter than fuzzy matching but tolerant of:
        ٱ / ا
        ى / ي
        dagger alif
        harakat
    """
    if not isinstance(text, str):
        return None

    text = text.replace(
        QURANIC_MADDA,
        "",
    )

    text = unicodedata.normalize(
        "NFC",
        text,
    )

    text = (
        text
        .replace("ٱ", "ا")
        .replace("ى", "ي")
        .replace(DAGGER_ALIF, "ا")
        .replace("ـ", "")
    )

    text = "".join(
        char
        for char in text
        if unicodedata.category(char)
        != "Mn"
    )

    return text

def restrict_if_possible(
    group,
    mask,
):
    """
    Apply a preference as a hard filter only if at least
    one candidate satisfies it.
    """
    mask = mask.fillna(False)

    if mask.any():
        return group[mask].copy()

    return group

def rank_occurrences(
    vocabulary_id,
    row,
    vocabulary_occurrences,
    *, vocalized_key=None,
):
    group = vocabulary_occurrences[
        vocabulary_occurrences[
            "Vocabulary ID"
        ]
        == vocabulary_id
    ].copy()

    if group.empty:
        return group

    # ---------------------------------------------
    # 1. Prefer an orthographic word with no
    #    attached suffix when such an example exists.
    # ---------------------------------------------

    if "SuffixCount" in group.columns:
        group = restrict_if_possible(
            group,
            group["SuffixCount"]
            .fillna(0)
            .eq(0),
        )

    elif (
        "HasPronounSuffix"
        in group.columns
    ):
        group = restrict_if_possible(
            group,
            ~group[
                "HasPronounSuffix"
            ].fillna(False),
        )

    # ---------------------------------------------
    # 2. Prefer an exact LEXICAL SEGMENT match.
    #
    # الذي beats الذين.
    # كان beats inflected alternatives if available.
    # ---------------------------------------------

    headword_key = (
        surface_identity_key(
            row["Headword"]
        )
    )

    group["_lexical_key"] = (
        group["Arabic"]
        .apply(
            surface_identity_key
        )
    )

    group = restrict_if_possible(
        group,
        group["_lexical_key"]
        == headword_key,
    )

    # ---------------------------------------------
    # 3. Prefer the COMPLETE WRITTEN WORD itself to
    #    match the headword.
    #
    # This is the key fix for:
    #
    #     lexical segment = فِي
    #     whole word      = فِيمَا
    #
    # If standalone فِي exists, it wins.
    # ---------------------------------------------

    if "Quranic Word" in group.columns:
        group["_whole_word_key"] = (
            group[
                "Quranic Word"
            ]
            .apply(
                surface_identity_key
            )
        )

        group = restrict_if_possible(
            group,
            group["_whole_word_key"]
            == headword_key,
        )

    # ---------------------------------------------
    # 4. Prefer a word containing only one
    #    vocabulary-bearing QAC segment.
    #
    # This rejects compounds such as:
    #     فِيمَا = فِي + مَا
    #
    # while retaining them as fallbacks when a
    # lexeme never occurs independently.
    # ---------------------------------------------

    if (
        "VocabularySegmentCount"
        in group.columns
    ):
        group = restrict_if_possible(
            group,
            group[
                "VocabularySegmentCount"
            ]
            .fillna(0)
            .eq(1),
        )

    # ---------------------------------------------
    # 5. Prefer words with no prefixes.
    #
    # آمَنَ beats فَآمَنَ if both exist.
    # ---------------------------------------------

    if "PrefixCount" in group.columns:
        group = restrict_if_possible(
            group,
            group["PrefixCount"]
            .fillna(0)
            .eq(0),
        )

    # ---------------------------------------------
    # 6. For nominal lexemes, prefer singular.
    # ---------------------------------------------

    pos = set(
        ensure_list(
            row.get("POS")
        )
    )

    if (
        pos & {"N", "ADJ"}
        and "Number"
        in group.columns
    ):
        group = restrict_if_possible(
            group,
            group["Number"]
            .fillna("")
            .eq("S"),
        )

    # ---------------------------------------------
    # 7. Only now use vocalized similarity.
    # ---------------------------------------------

    group[
        "_vocalized_similarity"
    ] = (
        group["Arabic"]
        .apply(
            lambda form:
                vocalized_similarity(
                    row["Headword"],
                    form,
                    compare_key=vocalized_key,
                )
        )
    )

    # ---------------------------------------------
    # 8. Other quality criteria.
    # ---------------------------------------------

    group["_has_audio_path"] = (
        group["Audio"]
        .fillna("")
        .astype(str)
        .str.strip()
        .ne("")
    )

    if "Clean Occurrence" in group.columns:
        group["_clean"] = (
            group[
                "Clean Occurrence"
            ].fillna(False)
        )
    else:
        group["_clean"] = False

    if (
        "Occurrence Tier"
        in group.columns
    ):
        group["_tier"] = (
            pd.to_numeric(
                group[
                    "Occurrence Tier"
                ],
                errors="coerce",
            )
            .fillna(999)
        )
    else:
        group["_tier"] = 999

    group["_waqf_word_count"] = (
        pd.to_numeric(
            group[
                "Waqf Word Count"
            ],
            errors="coerce",
        )
        .fillna(999)
    )

    group = group.sort_values(
        by=[
            "_vocalized_similarity",
            "_waqf_word_count",
            "_clean",
            "_has_audio_path",
            "_tier",
            "Surah",
            "Ayah",
            "Word",
            "Segment",
        ],
        ascending=[
            False,
            True,
            False,
            False,
            True,
            True,
            True,
            True,
            True,
        ],
    )

    return group

def occurrence_record(
    chosen
):
    cleaned_english = (
        chosen.get(
            "Cleaned English"
        )
    )

    if is_blank(
        cleaned_english
    ):
        cleaned_english = (
            chosen.get(
                "English",
                ""
            )
        )

    audio_path = (
        chosen.get(
            "Audio",
            ""
        )
    )

    if is_blank(audio_path):
        audio_path = ""

    quranic_word = (
        chosen.get(
            "Quranic Word",
            ""
        )
    )

    if is_blank(quranic_word):
        # Defensive fallback only.
        quranic_word = (
            chosen.get(
                "Arabic",
                ""
            )
        )

    return {
        # QAC lexical segment belonging to the lexeme.
        "Lexical Occurrence":
            chosen.get(
                "Arabic",
                ""
            ),

        # Complete orthographic word. This is what the
        # word-level audio corresponds to.
        "Quranic Word":
            quranic_word,

        "Occurrence Gloss":
            cleaned_english,

        "Example Surah":
            int(
                chosen["Surah"]
            ),

        "Example Ayah":
            int(
                chosen["Ayah"]
            ),

        "Example Word":
            int(
                chosen["Word"]
            ),

        "Example Segment":
            int(
                chosen["Segment"]
            ),

        "Example Reference": (
            f"{int(chosen['Surah'])}:"
            f"{int(chosen['Ayah'])}"
        ),

        "Audio Path":
            audio_path,

        "Audio URL": (
            urljoin(
                AUDIO_BASE_URL,
                str(audio_path)
                .lstrip("/"),
            )
            if audio_path
            else ""
        ),

        "Waqf Word Count":
            chosen.get(
                "Waqf Word Count",
                "",
            ),

        "Context Before Arabic":
            chosen.get(
                "Context Before Arabic",
                "",
            ),

        "Context Target Arabic":
            chosen.get(
                "Context Target Arabic",
                quranic_word,
            ),

        "Context After Arabic":
            chosen.get(
                "Context After Arabic",
                "",
            ),

        "Context English":
            chosen.get(
                "Context English",
                "",
            ),
    }

def choose_representative_occurrence(
    vocabulary_id,
    row,
    vocabulary_occurrences,
    *, vocalized_key=None,
):
    """
    Choose the best TEXTUAL occurrence only.

    IMPORTANT:
    Do not make network requests here. The old version checked
    audio availability for every lexeme while building the table,
    which made this cell take many minutes.

    Audio availability / fallback is handled later, only when
    we actually build an Anki package.
    """
    ranked = rank_occurrences(
        vocabulary_id,
        row,
        vocabulary_occurrences,
        vocalized_key=vocalized_key,
    )

    if ranked.empty:
        return {}

    result = occurrence_record(
        ranked.iloc[0]
    )

    # None = not checked yet.
    result[
        "Audio Available"
    ] = None

    return result


def build_context_legacy(occurrences, quranmorph_df, qf_df, tanzil_path):
    'Build unchanged pause contexts from explicit Tanzil and parsed source tables.'
    vocabulary_occurrences = occurrences.copy(deep=True)
    quranmorph_words = quranmorph_words_legacy(quranmorph_df)
    qf_database = qf_df.copy(deep=True)
    key = KEY
    tanzil_ayahs = load_tanzil_ayahs(
        Path(tanzil_path), quranmorph_words
    )

    pause_mark_count = sum(
        sum(
            text.count(mark)
            for mark in ALL_WAQF_SIGNS
        )
        for text in tanzil_ayahs[
            "Tanzil Text"
        ]
    )

    if pause_mark_count == 0:
        raise ValueError(
            "No Tanzil pause marks were detected in quran-simple.txt. "
            "Please redownload it with 'Include pause marks' enabled."
        )

    qf_glosses = (
        qf_database[
            key + ["English"]
        ]
        .drop_duplicates(
            key
        )
        .copy()
    )

    assert not qf_glosses.duplicated(
        key
    ).any()

    qf_gloss_lookup = {
        (
            int(row.Surah),
            int(row.Ayah),
            int(row.Word),
        ): str(row.English).strip()

        for row in qf_glosses.itertuples(
            index=False
        )
    }

    expected_word_counts = (
        quranmorph_words
        .groupby(
            ["Surah", "Ayah"]
        )
        .size()
        .rename("Expected Word Count")
    )

    context_rows = []

    count_mismatches = []

    for ayah_row in tanzil_ayahs.itertuples(
        index=False
    ):
        surah = int(
            getattr(ayah_row, "Surah")
        )

        ayah = int(
            getattr(ayah_row, "Ayah")
        )

        text = getattr(
            ayah_row,
            "_2",  # third tuple field: Tanzil Text
        )

        words, boundary_after = (
            split_tanzil_ayah(
                surah,
                ayah,
                text,
            )
        )

        expected_count = int(
            expected_word_counts.loc[
                (surah, ayah)
            ]
        )

        if len(words) != expected_count:
            count_mismatches.append(
                {
                    "Surah": surah,
                    "Ayah": ayah,
                    "Expected": expected_count,
                    "Tanzil": len(words),
                    "Text": text,
                }
            )
            continue

        segment_start = 1

        for segment_end in sorted(
            boundary_after
        ):
            if segment_end < segment_start:
                continue

            segment_words = words[
                segment_start - 1:
                segment_end
            ]

            ending_mark = (
                boundary_after[
                    segment_end
                ]
            )

            segment_glosses = [
                qf_gloss_lookup.get(
                    (
                        surah,
                        ayah,
                        word_position,
                    ),
                    "",
                )
                for word_position
                in range(
                    segment_start,
                    segment_end + 1,
                )
            ]

            context_english = " / ".join(
                gloss
                for gloss in segment_glosses
                if gloss
            )

            for word_position in range(
                segment_start,
                segment_end + 1,
            ):
                local_index = (
                    word_position
                    - segment_start
                )

                before = " ".join(
                    segment_words[
                        :local_index
                    ]
                )

                target = segment_words[
                    local_index
                ]

                after_words = list(
                    segment_words[
                        local_index + 1:
                    ]
                )

                after = " ".join(
                    after_words
                )

                # Preserve the pause sign visually at the end
                # of the context segment.
                if ending_mark:
                    if after:
                        after = (
                            after
                            + " "
                            + ending_mark
                        )
                    else:
                        after = ending_mark

                context_rows.append(
                    {
                        "Surah": surah,
                        "Ayah": ayah,
                        "Word": word_position,

                        "Waqf Start Word":
                            segment_start,

                        "Waqf End Word":
                            segment_end,

                        "Waqf Word Count":
                            (
                                segment_end
                                - segment_start
                                + 1
                            ),

                        "Context Before Arabic":
                            before,

                        "Context Target Arabic":
                            target,

                        "Context After Arabic":
                            after,

                        "Context English":
                            context_english,

                        "Waqf Ending Mark":
                            ending_mark,
                    }
                )

            segment_start = (
                segment_end + 1
            )

    if count_mismatches:
        mismatch_df = pd.DataFrame(
            count_mismatches
        )


        raise RuntimeError(
            "Unexpected Tanzil/QuranMorph word-count alignment "
            f"failure for {len(count_mismatches)} ayahs after applying "
            "the audited Uthmani boundary fixes. "
            "Inspect the mismatched source coordinates."
        )

    waqf_context_map = pd.DataFrame(
        context_rows
    )

    assert not waqf_context_map.duplicated(
        key
    ).any()

    assert len(
        waqf_context_map
    ) == len(
        quranmorph_words
    )

    context_columns = [
        "Waqf Start Word",
        "Waqf End Word",
        "Waqf Word Count",
        "Context Before Arabic",
        "Context Target Arabic",
        "Context After Arabic",
        "Context English",
        "Waqf Ending Mark",
    ]

    vocabulary_occurrences = (
        vocabulary_occurrences
        .drop(
            columns=context_columns,
            errors="ignore",
        )
        .merge(
            waqf_context_map[
                key + context_columns
            ],
            on=key,
            how="left",
            validate="many_to_one",
        )
    )

    assert (
        vocabulary_occurrences[
            "Waqf Word Count"
        ]
        .notna()
        .all()
    )

    return vocabulary_occurrences, waqf_context_map


def select_examples_legacy(work, occurrences, *, vocalized_key=None):
    'Choose textual examples offline; optional key only affects vocalized similarity.'
    work = work.copy(deep=True)
    vocabulary_occurrences = occurrences
    occurrence_records = []

    for vocabulary_id, row in (
        work.iterrows()
    ):
        result = (
            choose_representative_occurrence(
                vocabulary_id,
                row,
                vocabulary_occurrences,
                vocalized_key=vocalized_key,
            )
        )

        result[
            "Vocabulary ID"
        ] = vocabulary_id

        occurrence_records.append(
            result
        )

    selected_occurrences = (
        pd.DataFrame(
            occurrence_records
        )
        .set_index(
            "Vocabulary ID"
        )
    )

    columns_to_replace = (
        selected_occurrences.columns
        .intersection(
            work.columns
        )
    )

    work = (
        work
        .drop(
            columns=columns_to_replace,
            errors="ignore",
        )
        .join(
            selected_occurrences
        )
    )

    return work
