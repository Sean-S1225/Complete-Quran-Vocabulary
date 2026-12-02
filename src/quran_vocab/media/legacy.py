"""Explicit legacy media operations from 04 c15, c23 and c26.

Known status-only validation, non-atomic writes, source naming and filtered
fallback behavior remain unchanged. This adapter is not the approved future
media resolver. Construction/import performs no network calls or directory writes.
"""
from __future__ import annotations
from pathlib import Path
from urllib.parse import urljoin
import hashlib
from quran_vocab.finalize.legacy import is_blank, AUDIO_BASE_URL
from quran_vocab.context.legacy import rank_occurrences as rank_occurrences_legacy, occurrence_record

def audio_media_name(
    vocabulary_id,
    example_reference,
    audio_path,
):
    """
    Deterministic media filename.

    Audio Path itself encodes surah/ayah/word, so we do not need
    to depend on a separate Example Word column.
    """
    identity = (
        f"{vocabulary_id}|"
        f"{example_reference}|"
        f"{audio_path}"
    )

    digest = hashlib.sha1(
        identity.encode(
            "utf-8"
        )
    ).hexdigest()[:12]

    return (
        f"quran_vocab_"
        f"{digest}.mp3"
    )

class LegacyMediaResolver:
    """Hold explicit immutable stage references and a caller-selected media path."""

    def __init__(self, work, occurrences, media_dir, session=None):
        self.work = work
        self.occurrences = occurrences
        self.media_dir = Path(media_dir)
        self._session = session
        self._audio_availability_cache = {}

    @property
    def session(self):
        if self._session is None:
            import requests
            self._session = requests.Session()
        return self._session

    def download_audio(
        self,
        relative_path,
        target_name,
        force=False,
    ):
        MEDIA_DIR = self.media_dir
        MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        session = self.session
        if is_blank(
            relative_path
        ):
            return None

        relative_path = (
            str(relative_path)
            .lstrip("/")
        )

        url = urljoin(
            AUDIO_BASE_URL,
            relative_path,
        )

        target = (
            MEDIA_DIR
            / target_name
        )

        if (
            target.exists()
            and not force
        ):
            return target

        try:
            response = session.get(
                url,
                timeout=30,
            )

            response.raise_for_status()

            target.write_bytes(
                response.content
            )

            return target

        except Exception as exc:
            print(
                f"Audio failed: "
                f"{relative_path}: "
                f"{exc}"
            )

            return None

    def audio_exists(
        self,
        audio_path,
    ):
        import requests
        _audio_availability_cache = self._audio_availability_cache
        _audio_check_session = self.session
        if is_blank(audio_path):
            return False

        audio_path = (
            str(audio_path)
            .lstrip("/")
        )

        if (
            audio_path
            in _audio_availability_cache
        ):
            return (
                _audio_availability_cache[
                    audio_path
                ]
            )

        url = urljoin(
            AUDIO_BASE_URL,
            audio_path,
        )

        try:
            response = (
                _audio_check_session.get(
                    url,
                    timeout=15,
                    stream=True,
                )
            )

            exists = (
                response.status_code
                == 200
            )

            response.close()

        except requests.RequestException:
            exists = False

        _audio_availability_cache[
            audio_path
        ] = exists

        return exists

    def download_candidate_audio(
        self,
        vocabulary_id,
        record,
        force=True,
    ):
        download_audio = self.download_audio
        audio_path = record.get(
            "Audio Path",
            "",
        )

        if is_blank(audio_path):
            return None

        target_name = audio_media_name(
            vocabulary_id,
            record.get(
                "Example Reference",
                "",
            ),
            audio_path,
        )

        return download_audio(
            audio_path,
            target_name=target_name,
            force=force,
        )

    def resolve_audio_for_card(
        self,
        vocabulary_id,
        lexicon_row,
        force=True,
    ):
        """
        Try the occurrence already selected for the card first.

        If its CDN asset is missing, try the remaining ranked
        occurrences for this lexeme. If a fallback is used, return
        its occurrence record too so the displayed Qur'anic word,
        gloss, and reference stay synchronized with the audio.

        Network access therefore happens only for cards that are
        actually being packaged, not for all 4,875 lexemes during
        dataframe construction.
        """
        download_candidate_audio = self.download_candidate_audio
        work = self.work
        rank_occurrences = lambda vocabulary_id, row: rank_occurrences_legacy(vocabulary_id, row, self.occurrences)

        primary_record = {
            "Quranic Word":
                lexicon_row.get(
                    "Quranic Form",
                    "",
                ),

            "Occurrence Gloss":
                lexicon_row.get(
                    "Occurrence Gloss",
                    "",
                ),

            "Example Reference":
                lexicon_row.get(
                    "Example Reference",
                    "",
                ),

            "Audio Path":
                lexicon_row.get(
                    "Audio Path",
                    "",
                ),

            "Context Before Arabic":
                lexicon_row.get(
                    "Context Before Arabic",
                    "",
                ),

            "Context Target Arabic":
                lexicon_row.get(
                    "Context Target Arabic",
                    "",
                ),

            "Context After Arabic":
                lexicon_row.get(
                    "Context After Arabic",
                    "",
                ),

            "Context English":
                lexicon_row.get(
                    "Context English",
                    "",
                ),

            "Waqf Word Count":
                lexicon_row.get(
                    "Waqf Word Count",
                    "",
                ),
        }

        primary_audio = (
            download_candidate_audio(
                vocabulary_id,
                primary_record,
                force=force,
            )
        )

        if primary_audio is not None:
            return (
                primary_audio,
                primary_record,
                False,
            )

        # The preferred occurrence had no usable audio.
        # Try other ranked occurrences.
        work_row = work.loc[
            vocabulary_id
        ]

        ranked = rank_occurrences(
            vocabulary_id,
            work_row,
        )

        for _, candidate in (
            ranked.iloc[1:].iterrows()
        ):
            record = occurrence_record(
                candidate
            )

            # Skip the same source path if it somehow reappears.
            if (
                record.get("Audio Path")
                == primary_record.get("Audio Path")
            ):
                continue

            audio_file = (
                download_candidate_audio(
                    vocabulary_id,
                    record,
                    force=force,
                )
            )

            if audio_file is not None:
                return (
                    audio_file,
                    record,
                    True,
                )

        return (
            None,
            primary_record,
            False,
        )
