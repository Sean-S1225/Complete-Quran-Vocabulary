"""Synthetic notebook 04 extraction contracts, independent of private inputs."""

from collections import Counter
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

import pandas as pd

from quran_vocab.anki.legacy import MODEL_FIELDS, build_anki_package
from quran_vocab.context.legacy import (
    build_context_legacy,
    rank_occurrences,
    select_examples_legacy,
)
from quran_vocab.finalize.legacy import (
    finalize_legacy,
    finalize_lexical_legacy,
    prepare_inputs_legacy,
)
from quran_vocab.media.legacy import LegacyMediaResolver


def fixture_tables():
    entry = {
        "word": "كِتَاب", "pos": "noun",
        "senses": [{"glosses": ["book"]}],
        "forms": [{"form": "كُتُب", "tags": ["plural"]}],
    }
    vocabulary = pd.DataFrame([{
        "Vocabulary ID": "book", "Lemma": "كِتَاب", "QAC Lemma": "كِتَاب",
        "POS": ["N"], "Root": "كتب", "ObservedForms": ["كِتَاب"],
        "Frequency": 1, "Frequency Rank": 1, "Surahs": [1], "Juzs": [1],
        "Definition Evidence": Counter({"book": 1}),
        "QuranMorphMatchForms": ["كِتَاب"], "Wiktionary Match Status": "matched",
        "Wiktionary POS Candidates": [{"entry": entry}],
    }]).set_index("Vocabulary ID")
    occurrences = pd.DataFrame([{
        "Vocabulary ID": "book", "Surah": 1, "Ayah": 1, "Word": 1,
        "Segment": 1, "Arabic": "كِتَاب", "English": "book",
        "Cleaned English": "book", "Hizb": 1, "Rub el Hizb": 1,
    }])
    manual = pd.DataFrame(columns=[
        "Vocabulary ID", "Manual Headword", "Manual Plural", "Manual Definition",
        "Manual Notes", "Reviewed",
    ])
    quranmorph = pd.DataFrame([{
        "surah_number": 1, "verse_number": 1, "word_position": 1, "word": "كِتَاب",
    }])
    qf = occurrences[["Surah", "Ayah", "Word", "English"]].copy()
    return vocabulary, occurrences, manual, quranmorph, qf


class LegacyFinalizeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tanzil = Path(self.temp.name) / "tanzil.txt"
        self.tanzil.write_text("1|1|كِتَاب ۚ\n", encoding="utf-8")

    def run_fixture(self, **kwargs):
        tables = fixture_tables()
        return finalize_legacy(*tables, self.tanzil, **kwargs)

    def test_offline_pipeline_schema_identity_and_input_preservation(self):
        tables = fixture_tables()
        copies = [table.copy(deep=True) for table in tables]
        before = set(Path(self.temp.name).iterdir())
        work, final, occurrences, contexts = finalize_legacy(*tables, self.tanzil)
        for table, original in zip(tables, copies):
            pd.testing.assert_frame_equal(table, original)
        self.assertEqual(set(Path(self.temp.name).iterdir()), before)
        self.assertEqual((len(work), len(final), len(occurrences), len(contexts)), (1, 1, 1, 1))
        self.assertEqual(len(final.columns), 31)
        self.assertEqual(final.index.name, "Vocabulary ID")
        self.assertEqual(final.loc["book", "Headword"], "كِتَاب")
        self.assertEqual(final.loc["book", "Plural"], "كُتُب")
        self.assertEqual(final.loc["book", "Definition"], "book")
        self.assertEqual(final.loc["book", "Audio Path"], "wbw/001_001_001.mp3")
        self.assertIsNone(final.loc["book", "Audio Available"])
        self.assertEqual(contexts.loc[0, "Context After Arabic"], "ۚ")
        self.assertIn("Quran::Rub::001", final.loc["book", "Tags"])

    def test_hooks_replace_stages_without_mutating_legacy_defaults(self):
        called = []

        def lexical(vocabulary, manual):
            called.append("lexical")
            result = finalize_lexical_legacy(vocabulary, manual)
            result["Definition"] = "hook definition"
            return result

        def context(occurrences, qm, qf, tanzil):
            called.append("context")
            return build_context_legacy(occurrences, qm, qf, tanzil)

        def selection(work, occurrences):
            called.append("selection")
            return select_examples_legacy(work, occurrences, vocalized_key=lambda text: text)

        _, final, _, _ = self.run_fixture(
            lexical_strategy=lexical, context_strategy=context, selection_strategy=selection,
        )
        self.assertEqual(called, ["context", "lexical", "selection"])
        self.assertEqual(final.loc["book", "Definition"], "hook definition")
        self.assertEqual(self.run_fixture()[1].loc["book", "Definition"], "book")

    def test_representative_ranking_calls_explicit_compare_key(self):
        work, _, occurrences, _ = self.run_fixture()
        calls = []

        def compare_key(text):
            calls.append(text)
            return "same"

        ranked = rank_occurrences("book", work.loc["book"], occurrences, vocalized_key=compare_key)
        self.assertEqual(len(ranked), 1)
        self.assertEqual(calls, ["كِتَاب", "كِتَاب"])
        self.assertEqual(ranked.iloc[0]["_vocalized_similarity"], 1.0)

    def test_duplicate_manual_ids_and_count_mismatch_rejected(self):
        v, o, manual, qm, qf = fixture_tables()
        manual = pd.DataFrame([
            {"Vocabulary ID": "book"}, {"Vocabulary ID": "book"},
        ])
        with self.assertRaises(AssertionError):
            prepare_inputs_legacy(v, o, manual, qm)
        self.tanzil.write_text("1|1|كِتَاب آخر ۚ\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "word-count alignment"):
            build_context_legacy(o, qm, qf, self.tanzil)

    def test_legacy_media_is_explicit_and_characterizes_status_only_acceptance(self):
        class Session:
            def __init__(self):
                self.calls = []

            def get(self, url, **kwargs):
                self.calls.append(url)
                class Response:
                    content = b"<html>legacy deliberately accepts this</html>"
                    def raise_for_status(self):
                        pass
                return Response()

        media_dir = Path(self.temp.name) / "media"
        session = Session()
        resolver = LegacyMediaResolver(pd.DataFrame(), pd.DataFrame(), media_dir, session=session)
        self.assertFalse(media_dir.exists())
        self.assertEqual(session.calls, [])
        path = resolver.download_audio("wbw/example.mp3", "example.mp3")
        self.assertEqual(path.read_bytes(), b"<html>legacy deliberately accepts this</html>")
        self.assertEqual(len(session.calls), 1)
        resolver.download_audio("wbw/example.mp3", "example.mp3")
        self.assertEqual(len(session.calls), 1)

    def test_package_preserves_sixteen_field_positions_ids_and_guid_namespace(self):
        module = ModuleType("genanki")
        captured = {}

        class Model:
            def __init__(self, model_id, name, **kwargs):
                captured["model_id"] = model_id
                captured["model_fields"] = kwargs["fields"]

        class Deck:
            def __init__(self, deck_id, name):
                captured["deck_id"] = deck_id
                self.notes = []
            def add_note(self, note):
                self.notes.append(note)

        class Note:
            def __init__(self, **kwargs):
                captured["note"] = kwargs

        class Package:
            def __init__(self, deck):
                self.media_files = []
            def write_to_file(self, path):
                captured["output"] = path

        def guid_for(*parts):
            captured["guid_parts"] = parts
            return "synthetic-guid"

        module.Model, module.Deck, module.Note, module.Package = Model, Deck, Note, Package
        module.guid_for = guid_for
        final = self.run_fixture()[1]
        output = Path(self.temp.name) / "never-created.apkg"
        with patch.dict("sys.modules", {"genanki": module}), redirect_stdout(io.StringIO()):
            build_anki_package(final, output)
        self.assertFalse(output.exists())
        self.assertEqual(captured["model_id"], 1607392319)
        self.assertEqual(captured["deck_id"], 2059400110)
        self.assertEqual(captured["guid_parts"], ("CompleteQuranVocabulary", "book"))
        self.assertEqual([f["name"] for f in captured["model_fields"]], MODEL_FIELDS)
        fields = captured["note"]["fields"]
        self.assertEqual(len(fields), 16)
        self.assertEqual(fields[:4], ["book", "كِتَاب", "كُتُب", "book"])
        self.assertIn('<span class="context-target">كِتَاب</span>', fields[8])
        self.assertEqual(fields[9:12], ["book", "1:1", ""])


if __name__ == "__main__":
    unittest.main()
