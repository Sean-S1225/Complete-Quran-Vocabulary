"""Independent D08/P02 policy fixtures; no dataset or review-store writes."""

import unittest

import pandas as pd

from quran_vocab.corpus.build import legacy_vocabulary
from quran_vocab.corpus.identity import ALIASES, apply_identity_policy
from quran_vocab.corpus.morphology import ParseMorphology, convert_buckwalter_to_arabic
from quran_vocab.reports.frequency import frequency_report, validate_aggregation


def source_frame(entries):
    """Entries are (word, segment, raw form, POS, complete QAC morphology)."""
    records = []
    for word, segment, form, pos, morphology in entries:
        info = ParseMorphology(morphology)
        records.append({
            "Surah": 2, "Ayah": 1, "Word": word, "Segment": segment,
            "Position": f"(2:1:{word}:{segment})",
            "ArabicBuckwalter": form, "Arabic": convert_buckwalter_to_arabic(form),
            "POS": pos, "Morphology": morphology, "Morphology Info": info,
            "Root": info.get("Root"),
        })
    return pd.DataFrame(records)


def pronoun(word, form, signature="3MP", segment=1):
    return word, segment, form, "PRON", f"STEM|POS:PRON|{signature}"


def apply(entries):
    raw = source_frame(entries)
    return apply_identity_policy(raw, legacy_vocabulary(raw))


class IdentityPolicyTests(unittest.TestCase):
    def test_bound_vs_independent_occurrences_of_same_old_id(self):
        raw = source_frame([
            pronoun(1, "humo"),
            (2, 1, "la", "P", "PREFIX|l:P+"), pronoun(2, "humo", segment=2),
            (3, 1, "la", "EMPH", "PREFIX|l:EMPH+"), pronoun(3, "humo", segment=2),
            (4, 1, "bi", "P", "PREFIX|bi+"), pronoun(4, "himu", segment=2),
            (5, 1, "wa", "CONJ", "PREFIX|w:CONJ+"), pronoun(5, "humo", segment=2),
        ])
        legacy = legacy_vocabulary(raw)
        raw_before, legacy_before = raw.copy(deep=True), legacy.copy(deep=True)
        selected, mapping = apply_identity_policy(raw, legacy)
        self.assertEqual(selected.Word.tolist(), [1, 3, 5])
        self.assertEqual(set(selected["Vocabulary ID"]), {"PRON:humo"})
        self.assertEqual(len(mapping), 5)
        self.assertEqual(mapping.loc[mapping.Word.eq(2), "New Vocabulary ID"].iloc[0], "")
        self.assertEqual(mapping.loc[mapping.Word.eq(3), "New Vocabulary ID"].iloc[0], "PRON:humo")
        pd.testing.assert_frame_equal(raw, raw_before)
        pd.testing.assert_frame_equal(legacy, legacy_before)

    def test_exact_six_aliases_preserve_observed_forms(self):
        expected = {
            'PRON:>anaA"': 'PRON:>anaA',
            'PRON:>antum': 'PRON:>antumo',
            'PRON:>antumu': 'PRON:>antumo',
            'PRON:hum': 'PRON:humo',
            'PRON:humu': 'PRON:humo',
            'PRON:n~aHonu': 'PRON:naHonu',
        }
        self.assertEqual(ALIASES, expected)
        forms = [(">anaA", "1S"), ('>anaA"', "1S"),
                 (">antumo", "2MP"), (">antum", "2MP"), (">antumu", "2MP"),
                 ("humo", "3MP"), ("hum", "3MP"), ("humu", "3MP"),
                 ("naHonu", "1P"), ("n~aHonu", "1P")]
        selected, mapping = apply([pronoun(i, form, feature) for i, (form, feature) in enumerate(forms, 1)])
        self.assertEqual(selected.ArabicBuckwalter.tolist(), [form for form, _ in forms])
        self.assertEqual(selected["Vocabulary ID"].nunique(), 4)
        self.assertEqual(sum(mapping["Old Vocabulary ID"] != mapping["New Vocabulary ID"]), 6)
        self.assertTrue(selected.groupby("Vocabulary ID").Lemma.nunique().eq(1).all())

    def test_unknown_forms_features_and_companion_segments_fail_closed(self):
        fixtures = {
            "unknown raw form": [pronoun(1, "huway", "3MS")],
            "wrong person": [pronoun(1, "huwa", "2MS")],
            "unexpected morphology": [(1, 1, "huwa", "PRON", "STEM|POS:PRON|ACT|PCPL|3MS")],
            "unknown lemma": [(1, 1, "huwa", "PRON", "STEM|POS:PRON|LEM:huwa|3MS")],
            "following governor": [pronoun(1, "humo"), (1, 2, "la", "P", "PREFIX|l:P+")],
            "suffix companion": [pronoun(1, "huwa", "3MS"), (1, 2, "hu", "PRON", "SUFFIX|PRON:3MS")],
            "second stem": [pronoun(1, "huwa", "3MS"), (1, 2, "maA", "REL", "STEM|POS:REL|LEM:maA")],
            "unapproved prefix": [(1, 1, "sa", "FUT", "PREFIX|sa+"), pronoun(1, "huwa", "3MS", 2)],
        }
        for name, entries in fixtures.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                apply(entries)

    def test_qac_lemmas_homographs_and_hiyaho_remain_distinct(self):
        numbered = ["<i*aA2", ">aHoSaY`2", ">awofaY`2", "EaAd2", "EaSaA2", "EaSof2",
                    "Hayov2", "Sa`liH2", "baEol2", "huwd2", "ja`hiliy~ap2", "jawaAb2",
                    "maE2", "ma`lik2", "yugaAvu2"]
        entries = [(i, 1, "maA", "N", f"STEM|POS:N|LEM:{lemma}") for i, lemma in enumerate(numbered, 1)]
        entries.extend([
            (16, 1, "<iy~aAka", "PRON", "STEM|POS:PRON|LEM:<iy~aA|2MS"),
            (17, 1, "<iy~aAnaA", "PRON", "STEM|POS:PRON|LEM:<iy~aA|1P"),
            (18, 1, "maA", "REL", "STEM|POS:REL|LEM:maA"),
            (19, 1, "maA", "REL", "STEM|POS:REL|LEM:man"),
            pronoun(20, "hiYa", "3FS"), pronoun(21, "hiyaho", "3FS"),
        ])
        selected, mapping = apply(entries)
        self.assertEqual(selected["Vocabulary ID"].tolist(), numbered + ["<iy~aA", "<iy~aA", "maA", "man", "PRON:hiYa", "PRON:hiyaho"])
        self.assertTrue(mapping["Old Vocabulary ID"].eq(mapping["New Vocabulary ID"]).all())

    def test_unknown_bound_forms_are_not_silently_removed(self):
        forms = [
            pronoun(1, "huway", "3MS", 2),
            pronoun(1, ">anta", "2MS", 2),
            pronoun(1, "himo", "2MS", 2),
            (1, 2, "himo", "PRON", "STEM|POS:PRON|LEM:huwa|3MP"),
        ]
        for form in forms:
            with self.subTest(form=form), self.assertRaises(ValueError):
                apply([(1, 1, "bi", "P", "PREFIX|bi+"), form])

    def test_alias_without_survivor_occurrence_still_has_citation(self):
        selected, _ = apply([pronoun(1, "hum")])
        self.assertEqual(selected["Vocabulary ID"].tolist(), ["PRON:humo"])
        self.assertEqual(selected.Lemma.tolist(), [convert_buckwalter_to_arabic("humo")])

    def test_selected_frequency_uses_exact_ids_and_is_shuffle_stable(self):
        entries = [pronoun(1, "humo"), pronoun(2, "hum"),
                   (3, 1, "la", "P", "PREFIX|l:P+"), pronoun(3, "humo", segment=2),
                   pronoun(4, "huwa", "3MS"), pronoun(5, "huwa", "3MS")]
        selected, _ = apply(entries)
        report = frequency_report(selected)
        pd.testing.assert_frame_equal(report, frequency_report(selected.sample(frac=1, random_state=42)))
        self.assertEqual(report["Vocabulary ID"].tolist(), ["PRON:humo", "PRON:huwa"])
        self.assertEqual(report.Frequency.tolist(), [2, 2])
        self.assertEqual(report["Cumulative Selected Segment Fraction"].tolist(), [0.5, 1.0])

    def test_verb_voice_is_inflection_but_participle_identity_cannot_conflict(self):
        verbs = source_frame([
            (1, 1, "qaAla", "V", "STEM|POS:V|PERF|LEM:qaAla|ROOT:qwl|3MS"),
            (2, 1, "qiyla", "V", "STEM|POS:V|PERF|PASS|LEM:qaAla|ROOT:qwl|3MS"),
        ])
        validate_aggregation(legacy_vocabulary(verbs))
        participles = source_frame([
            (1, 1, "kaAtib", "N", "STEM|POS:N|ACT|PCPL|LEM:kaAtib|ROOT:ktb"),
            (2, 1, "makotuwb", "N", "STEM|POS:N|PASS|PCPL|LEM:kaAtib|ROOT:ktb"),
        ])
        with self.assertRaises(ValueError):
            validate_aggregation(legacy_vocabulary(participles))

    def test_derived_form_and_pos_manifest_conflicts_rejected(self):
        derived = source_frame([
            (1, 1, "Eal~ama", "V", "STEM|POS:V|PERF|(II)|LEM:Eal~ama|ROOT:Elm|3MS"),
            (2, 1, "Eal~ama", "V", "STEM|POS:V|PERF|(IV)|LEM:Eal~ama|ROOT:Elm|3MS"),
        ])
        with self.assertRaises(ValueError):
            validate_aggregation(legacy_vocabulary(derived))
        mixed = legacy_vocabulary(source_frame([
            (1, 1, "kaAtib", "N", "STEM|POS:N|ACT|PCPL|LEM:kaAtib|ROOT:ktb"),
            (2, 1, "kaAtib", "ADJ", "STEM|POS:ADJ|ACT|PCPL|LEM:kaAtib|ROOT:ktb"),
        ]))
        validate_aggregation(mixed, expected_pos={"kaAtib": {"N", "ADJ"}})
        for baseline in [{"kaAtib": {"N"}}, {}]:
            with self.subTest(baseline=baseline), self.assertRaises(ValueError):
                validate_aggregation(mixed, expected_pos=baseline)


if __name__ == "__main__":
    unittest.main()
