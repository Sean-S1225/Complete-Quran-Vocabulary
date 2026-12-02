"""Notebook 04 c24–26 schema, templates, GUIDs and explicit package export.

Model/deck IDs and all sixteen field positions retain notebook identity. Package
writing is explicit. The default export is offline; callers may explicitly opt
into the separate legacy media resolver, whose known defects remain documented.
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
from quran_vocab.finalize.legacy import is_blank

DECK_ID = 2059400110
MODEL_ID = 1607392319
DECK_NAME = "Complete Qur'an Vocabulary"
GUID_NAMESPACE = "CompleteQuranVocabulary"
MODEL_FIELDS = [
    "VocabularyID",
    "Headword",
    "Plural",
    "Definition",
    "Root",
    "POS",
    "Frequency",
    "FrequencyRank",
    "QuranicForm",
    "OccurrenceGloss",
    "ExampleReference",
    "Audio",
    "ObservedForms",
    "HeadwordSource",
    "DefinitionSource",
    "NeedsReview",
]


def make_anki_model():
    'Construct the unchanged notebook model only when called.'
    import genanki
    anki_model = genanki.Model(MODEL_ID, 'Complete Quran Vocabulary Model', fields=[{'name': field} for field in MODEL_FIELDS], templates=[{'name': 'Arabic → English', 'qfmt': '\n<div class="card-container">\n\n    <div class="headword arabic">\n        {{Headword}}\n    </div>\n\n    {{#Plural}}\n    <div class="plural arabic">\n        {{Plural}}\n    </div>\n    {{/Plural}}\n\n</div>\n', 'afmt': '\n<div class="card-container">\n\n    <div class="headword arabic">\n        {{Headword}}\n    </div>\n\n    {{#Plural}}\n    <div class="plural arabic">\n        {{Plural}}\n    </div>\n    {{/Plural}}\n\n    <hr id="answer">\n\n    <div class="definition">\n        {{Definition}}\n    </div>\n\n    <div class="metadata">\n        {{#Root}}\n        <div>\n            <span class="label">Root</span>\n            <span class="arabic root">{{Root}}</span>\n        </div>\n        {{/Root}}\n\n        {{#POS}}\n        <div>\n            <span class="label">POS</span>\n            {{POS}}\n        </div>\n        {{/POS}}\n    </div>\n\n    {{#QuranicForm}}\n    <div class="occurrence">\n\n        <div class="occurrence-label">\n            Qur\'anic context\n        </div>\n\n        <div class="occurrence-arabic arabic">\n            {{QuranicForm}}\n        </div>\n\n        {{Audio}}\n\n        {{#OccurrenceGloss}}\n        <div class="occurrence-gloss context-english">\n            {{OccurrenceGloss}}\n        </div>\n        {{/OccurrenceGloss}}\n\n        <div class="reference">\n            Qur\'an {{ExampleReference}}\n        </div>\n\n        <div class="reference">\n            Pause segmentation: Tanzil.net\n        </div>\n\n    </div>\n    {{/QuranicForm}}\n\n    <div class="footer">\n        Frequency: {{Frequency}}\n        · Rank: {{FrequencyRank}}\n    </div>\n\n</div>\n'}], css='\n.card {\n    font-family:\n        -apple-system,\n        BlinkMacSystemFont,\n        "Segoe UI",\n        sans-serif;\n\n    font-size: 18px;\n    text-align: center;\n\n    color: #222;\n    background: #fff;\n}\n\n.card-container {\n    max-width: 700px;\n    margin: 0 auto;\n    padding: 18px;\n}\n\n.arabic {\n    direction: rtl;\n    unicode-bidi: isolate;\n\n    font-family:\n        "Noto Naskh Arabic",\n        "Amiri",\n        "Scheherazade New",\n        serif;\n}\n\n.headword {\n    font-size: 44px;\n    line-height: 1.5;\n    margin-bottom: 4px;\n}\n\n.plural {\n    font-size: 25px;\n    opacity: 0.72;\n    margin-bottom: 10px;\n}\n\n.definition {\n    font-size: 25px;\n    font-weight: 600;\n    margin: 22px 0;\n}\n\n.metadata {\n    font-size: 15px;\n    line-height: 1.8;\n    opacity: 0.75;\n}\n\n.label {\n    font-weight: 600;\n    margin-right: 8px;\n}\n\n.root {\n    font-size: 19px;\n}\n\n.occurrence {\n    margin-top: 24px;\n    padding-top: 18px;\n    border-top: 1px solid #ddd;\n}\n\n.occurrence-label {\n    font-size: 12px;\n    text-transform: uppercase;\n    letter-spacing: 0.08em;\n    opacity: 0.55;\n}\n\n.occurrence-arabic {\n    font-size: 31px;\n    line-height: 1.9;\n    margin: 10px 0;\n}\n\n.context-target {\n    font-weight: 700;\n    color: #b84a3a;\n}\n\n.context-english {\n    font-size: 15px;\n    line-height: 1.65;\n    opacity: 0.78;\n    margin-top: 10px;\n}\n\n.occurrence-gloss {\n    font-size: 15px;\n    opacity: 0.7;\n    margin-top: 8px;\n}\n\n.reference {\n    font-size: 13px;\n    opacity: 0.5;\n    margin-top: 6px;\n}\n\n.footer {\n    margin-top: 24px;\n    font-size: 12px;\n    opacity: 0.4;\n}\n\n#answer {\n    margin-top: 18px;\n    border: 0;\n    border-top: 1px solid #ddd;\n}\n')
    return anki_model

def anki_text(value):
    if is_blank(value):
        return ""

    return (
        html.escape(
            str(value)
        )
        .replace(
            "\n",
            "<br>"
        )
    )

def anki_context_html(row):
    """
    Render a pause-bounded Arabic context phrase.

    The selected orthographic word is highlighted, while the
    surrounding Tanzil text remains escaped and unchanged.
    """
    before = row.get(
        "Context Before Arabic",
        "",
    )

    target = row.get(
        "Context Target Arabic",
        "",
    )

    after = row.get(
        "Context After Arabic",
        "",
    )

    pieces = []

    if not is_blank(before):
        pieces.append(
            html.escape(
                str(before)
            )
        )

    if not is_blank(target):
        pieces.append(
            '<span class="context-target">'
            + html.escape(
                str(target)
            )
            + "</span>"
        )

    if not is_blank(after):
        pieces.append(
            html.escape(
                str(after)
            )
        )

    if pieces:
        return " ".join(
            pieces
        )

    # Defensive fallback.
    return anki_text(
        row.get(
            "Quranic Form",
            "",
        )
    )

def row_tags(row):
    tags = str(
        row.get(
            "Tags",
            ""
        )
    )

    return [
        tag
        for tag
        in tags.split()
        if tag
    ]

def build_anki_package(
    lexicon,
    output_path,
    *,
    resolver=None,
    download_audio=False,
    force_audio=True,
):
    import genanki
    anki_model = make_anki_model()
    output_path = Path(output_path)
    if download_audio and resolver is None:
        raise ValueError("Explicit media resolver is required when download_audio=True")
    resolve_audio_for_card = resolver.resolve_audio_for_card if resolver is not None else None
    deck = genanki.Deck(
        DECK_ID,
        DECK_NAME,
    )

    media_files = []

    lexicon = (
        lexicon
        .sort_values(
            "Frequency Rank"
        )
    )

    for number, (
        vocabulary_id,
        row,
    ) in enumerate(
        lexicon.iterrows(),
        start=1,
    ):

        # Work on a copy so a fallback audio occurrence does not
        # mutate final_lexicon.
        card_row = row.copy()

        audio_field = ""

        if (
            download_audio
            and not is_blank(
                card_row["Audio Path"]
            )
        ):
            (
                audio_file,
                audio_record,
                used_fallback,
            ) = resolve_audio_for_card(
                vocabulary_id,
                card_row,
                force=force_audio,
            )

            if audio_file is not None:
                media_files.append(
                    str(audio_file)
                )

                audio_field = (
                    "[sound:"
                    + audio_file.name
                    + "]"
                )

                # Keep text/reference synchronized with the
                # recording if a fallback occurrence was needed.
                if used_fallback:
                    card_row[
                        "Quranic Form"
                    ] = audio_record.get(
                        "Quranic Word",
                        card_row[
                            "Quranic Form"
                        ],
                    )

                    card_row[
                        "Occurrence Gloss"
                    ] = audio_record.get(
                        "Occurrence Gloss",
                        card_row[
                            "Occurrence Gloss"
                        ],
                    )

                    card_row[
                        "Example Reference"
                    ] = audio_record.get(
                        "Example Reference",
                        card_row[
                            "Example Reference"
                        ],
                    )

                    card_row[
                        "Audio Path"
                    ] = audio_record.get(
                        "Audio Path",
                        card_row[
                            "Audio Path"
                        ],
                    )

                    for context_column in [
                        "Context Before Arabic",
                        "Context Target Arabic",
                        "Context After Arabic",
                        "Context English",
                        "Waqf Word Count",
                    ]:
                        card_row[
                            context_column
                        ] = audio_record.get(
                            context_column,
                            card_row.get(
                                context_column,
                                "",
                            ),
                        )

        fields = [
            anki_text(
                vocabulary_id
            ),
            anki_text(
                card_row["Headword"]
            ),
            anki_text(
                card_row["Plural"]
            ),
            anki_text(
                card_row["Definition"]
            ),
            anki_text(
                card_row["Root"]
            ),
            anki_text(
                card_row["POS"]
            ),
            str(
                int(
                    card_row["Frequency"]
                )
            ),
            str(
                int(
                    card_row[
                        "Frequency Rank"
                    ]
                )
            ),
            anki_context_html(
                card_row
            ),
            anki_text(
                card_row.get(
                    "Context English",
                    card_row[
                        "Occurrence Gloss"
                    ],
                )
            ),
            anki_text(
                card_row[
                    "Example Reference"
                ]
            ),
            audio_field,
            anki_text(
                card_row[
                    "Observed Forms"
                ]
            ),
            anki_text(
                card_row[
                    "Headword Source"
                ]
            ),
            anki_text(
                card_row[
                    "Definition Source"
                ]
            ),
            str(
                bool(
                    card_row[
                        "Auto QA Flag"
                    ]
                )
            ),
        ]

        note = genanki.Note(
            model=anki_model,

            fields=fields,

            tags=row_tags(
                card_row
            ),

            # Stable identity across future regenerations.
            guid=genanki.guid_for(
                "CompleteQuranVocabulary",
                str(
                    vocabulary_id
                ),
            ),
        )

        deck.add_note(
            note
        )

        if (
            number % 25
            == 0
        ):
            print(
                f"Processed "
                f"{number}/"
                f"{len(lexicon)}"
            )

    package = genanki.Package(
        deck
    )

    package.media_files = (
        sorted(
            set(
                media_files
            )
        )
    )

    package.write_to_file(
        str(
            output_path
        )
    )

    print(
        "Created:",
        output_path.resolve()
    )
