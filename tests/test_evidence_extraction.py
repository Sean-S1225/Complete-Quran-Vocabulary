"""Bounded evidence-stage contracts using synthetic tables and dictionary data."""

from collections import Counter
import json
from pathlib import Path
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from quran_vocab.lexicon.evidence import (
    build_evidence,
    serialize_dataframe_for_csv,
    serialize_nested_value,
)


def fixture_tables():
    merged = pd.DataFrame([
        [1, 1, 1, 1, 1, "book", "كتاب", "كتب", "N", "STEM|POS:N", "كِتَاب", "None"],
        [1, 1, 2, 2, 1, "book", "كتاب", "كتب", "N", "STEM|POS:N", "كِتَاب", "in book"],
        [1, 1, 3, 1, 1, "unknown", "كبد", "كبد", "N", "STEM|POS:N", "كَبِد", "their liver"],
        [1, 1, 4, 1, 1, "conflict", "فعل", "فعل", "V", "STEM|POS:V", "فَعَل", "did"],
    ], columns=["Surah", "Ayah", "Word", "Segment", "Juz", "Vocabulary ID", "Lemma", "Root", "POS", "Morphology", "Arabic", "English"])
    qac = merged[["Surah", "Ayah", "Word", "Segment", "Morphology", "POS"]].copy()
    qac = pd.concat([qac, pd.DataFrame([
        [1, 1, 2, 1, "PREFIX|bi+", "P"],
        [1, 1, 3, 2, "SUFFIX|PRON:3MP", "PRON"],
    ], columns=qac.columns)], ignore_index=True)
    qm = pd.DataFrame([
        [1, 1, 1, "كتاب", "N", "b", "كِتَابٌ2 | كِتَابٌ ب"],
        [1, 1, 2, "بكتاب", "N", "b", "كِتَابٌ2"],
        [1, 1, 3, "كبدهم", "N", "u", "كَبِدٌ"],
        [1, 1, 4, "فعل", "V", "c", "فَعَلَ"],
    ], columns=["surah_number", "verse_number", "word_position", "word", "POS", "qabas_lemma_id", "qabas_lemma"])
    qf = merged[["Surah", "Ayah", "Word"]].copy()
    return merged, qac, qm, qf


class EvidenceExtractionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "dictionary.jsonl"
        entries = [
            {"word": "كتاب", "pos": "noun", "forms": [{"form": "كِتَابٌ", "tags": ["canonical"]}], "senses": [{"glosses": ["book"]}]},
            {"word": "فعل", "pos": "noun", "senses": [{"glosses": ["act"]}]},
        ]
        self.path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries), encoding="utf-8")

    def test_tables_tiers_queue_and_no_input_mutation(self):
        merged, qac, qm, qf = fixture_tables()
        originals = [frame.copy(deep=True) for frame in (merged, qac, qm, qf)]
        before = set(Path(self.temp.name).iterdir())
        frozen, occurrences, proposed = build_evidence(merged, qac, qm, self.path, qf, include_camel=False)
        for frame, original in zip((merged, qac, qm, qf), originals):
            pd.testing.assert_frame_equal(frame, original)
        self.assertEqual(set(Path(self.temp.name).iterdir()), before)
        self.assertEqual(frozen.index.tolist(), ["book", "conflict", "unknown"])
        self.assertEqual(frozen.loc["book", "Frequency"], 2)
        self.assertEqual(frozen.loc["book", "Definition Evidence"], Counter({"None": 1}))
        self.assertEqual(occurrences["Occurrence Tier"].tolist(), [1, 2, 3, 1])
        self.assertEqual(occurrences["Cleaned English"].tolist(), ["None", "book", "liver", "did"])
        self.assertEqual(frozen.loc["book", "Wiktionary Match Status"], "matched")
        self.assertEqual(frozen.loc["book", "Wiktionary Headword Candidate"], "كِتَابٌ")
        self.assertEqual(frozen.loc["book", "QuranMorphLemmaAlternatives"], ["كِتَابٌ", "كِتَابٌ ب"])
        self.assertEqual(frozen.loc["book", "QuranMorphMatchForms"], ["كِتَابٌ"])
        self.assertEqual(frozen.loc["conflict", "Wiktionary Match Status"], "pos-conflict")
        self.assertTrue(frozen["CAMeL Analysis Count"].isna().all())
        self.assertEqual(proposed["Vocabulary ID"].tolist(), ["unknown"])
        self.assertEqual(json.loads(proposed.loc[0, "Definition Evidence"]), {"liver": 1})
        self.assertEqual(proposed.loc[0, "Manual Headword"], "")
        self.assertFalse(proposed.loc[0, "Reviewed"])

    def test_camel_resource_analysis_tier_and_deduplication(self):
        database_module = ModuleType("camel_tools.morphology.database")
        analyzer_module = ModuleType("camel_tools.morphology.analyzer")
        calls = []

        class Database:
            def __init__(self, path):
                calls.append(("path", path))

            @staticmethod
            def builtin_db(name):
                calls.append(("builtin", name))
                return object()

        class Analyzer:
            def __init__(self, database):
                pass

            def analyze(self, form):
                calls.append(("analyze", form))
                result = {"lex": "كَبِد", "pos": "noun", "gloss": "liver", "num": "s"}
                return [result, result.copy()]

        database_module.MorphologyDB = Database
        analyzer_module.Analyzer = Analyzer
        with patch.dict("sys.modules", {
            "camel_tools.morphology.database": database_module,
            "camel_tools.morphology.analyzer": analyzer_module,
        }):
            merged, qac, qm, qf = fixture_tables()
            frozen, _, proposed = build_evidence(merged, qac, qm, self.path, qf)
            self.assertIn(("builtin", "calima-msa-r13"), calls)
            self.assertEqual(frozen.loc["unknown", "CAMeL Analysis Tier"], "vocalized")
            self.assertEqual(frozen.loc["unknown", "CAMeL Analysis Count"], 1)
            self.assertEqual(frozen.loc["unknown", "CAMeL Headwords"], ["كَبِد"])
            self.assertEqual(json.loads(proposed.loc[0, "CAMeL Headwords"]), ["كَبِد"])
            self.assertEqual([form for kind, form in calls if kind == "analyze"], ["كبد", "كَبِد"])
            calls.clear()
            build_evidence(merged, qac, qm, self.path, qf, camel_db_path=Path("/explicit/camel.db"))
            self.assertIn(("path", "/explicit/camel.db"), calls)
            self.assertFalse(any(kind == "builtin" for kind, _ in calls))

    def test_duplicate_quranmorph_coordinates_are_rejected(self):
        merged, qac, qm, qf = fixture_tables()
        duplicate_qm = pd.concat([qm, qm.iloc[[0]]], ignore_index=True)
        with self.assertRaises(pd.errors.MergeError):
            build_evidence(merged, qac, duplicate_qm, self.path, qf, include_camel=False)

    def test_nested_json_serializer_preserves_numpy_counts_and_input(self):
        value = {"counts": Counter({"كتاب": np.int64(2)}), "coordinates": [(np.int64(1), 2)], "set": {3, 1}}
        self.assertEqual(json.loads(serialize_nested_value(value)), {
            "counts": {"كتاب": 2}, "coordinates": [[1, 2]], "set": [1, 3],
        })
        source = pd.DataFrame({"nested": [value], "scalar": ["None"]})
        serialized = serialize_dataframe_for_csv(source)
        self.assertIs(source.loc[0, "nested"], value)
        self.assertEqual(serialized.loc[0, "scalar"], "None")
        self.assertIsInstance(serialized.loc[0, "nested"], str)


if __name__ == "__main__":
    unittest.main()
