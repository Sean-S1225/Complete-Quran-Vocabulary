import json
import unittest
from quran_vocab.anki.migration import reconcile_fields,reconcile_tags,identity_plan
from quran_vocab.anki.package import make_model
from quran_vocab.anki.legacy import MODEL_FIELDS,MODEL_ID,DECK_ID

class AnkiIntegrity(unittest.TestCase):
    def test_three_way_edits_preserve_local_conflicts(self):
        old={'Definition':'old','Headword':'same','Plural':''};local={**old,'Definition':'user'};incoming={**old,'Definition':'fixed','Headword':'updated'}
        merged,conflicts=reconcile_fields(old,local,incoming)
        self.assertEqual(merged['Definition'],'user');self.assertEqual(merged['Headword'],'same')
        self.assertIn('Definition',conflicts)
        tags=reconcile_tags(['NeedsReview','UserOld'],['NeedsReview','UserNew'],['Quran::Juz::01','UserOld'])
        self.assertIn('UserNew',tags);self.assertNotIn('UserOld',tags);self.assertNotIn('NeedsReview',tags)

    def test_identity_changes_only_plan_and_never_delete_history(self):
        rows=[{'Old Vocabulary ID':'a','New Vocabulary IDs':json.dumps(['b']),'Disposition':'alias'},
              {'Old Vocabulary ID':'c','New Vocabulary IDs':'[]','Disposition':'retired'}]
        plan=identity_plan(rows)
        self.assertFalse(plan['apply_supported'])
        self.assertTrue(all(not r['delete_old_note'] and not r['merge_scheduling'] for r in plan['records']))

    def test_model_contract_and_visible_labels(self):
        model=make_model()
        self.assertEqual(model.model_id,MODEL_ID)
        self.assertEqual([field['name'] for field in model.fields],MODEL_FIELDS)
        self.assertEqual(model.sort_field_index,7)
        self.assertIn('Experimental',model.templates[0]['qfmt'])
        self.assertIn('orthographic-word audio',model.templates[0]['afmt'])
        self.assertIn('word-by-word support',model.templates[0]['afmt'])
        self.assertIn('nightMode',model.css)

    def test_occurrence_conflicts_are_atomic_and_prefixed_user_tags_survive(self):
        old={'QuranicForm':'old context','OccurrenceGloss':'old English','ExampleReference':'1:1','Audio':'old.mp3'}
        local={**old,'QuranicForm':'user context'};incoming={k:'new '+v for k,v in old.items()}
        merged,conflicts=reconcile_fields(old,local,incoming)
        self.assertEqual(merged,local);self.assertIn('Audio',conflicts)
        tags=reconcile_tags(['Quran::Surah::001'],['Quran::Surah::001','Quran::MyStudy','Source::MyNote'],['Quran::Surah::002'])
        self.assertIn('Quran::MyStudy',tags);self.assertIn('Source::MyNote',tags);self.assertNotIn('Quran::Surah::001',tags)

    def test_update_plan_never_applies_and_preserves_retired_notes(self):
        from quran_vocab.anki.updates import plan_update
        fields=['']*16;fields[0]='a';fields[1]='word';fields[3]='old'
        previous={'field_order':MODEL_FIELDS,'semantic_notes':[{'guid':'g','fields':fields,'tags':['NeedsReview']}]}
        incoming={'field_order':MODEL_FIELDS,'semantic_notes':[{'guid':'g','fields':fields,'tags':['NeedsReview']}]}
        snapshot={'field_order':MODEL_FIELDS,'notes':[{'guid':'g','vocabulary_id':'a','fields':dict(zip(MODEL_FIELDS,fields)),'tags':['NeedsReview','Quran::MyStudy']},
                  {'guid':'retired','vocabulary_id':'old','fields':dict(zip(MODEL_FIELDS,fields)),'tags':[]}]}
        plan=plan_update(previous,incoming,snapshot)
        self.assertFalse(plan['apply_supported']);self.assertIn('Quran::MyStudy',plan['records'][0]['proposed_tags'])
        self.assertIn('retain',plan['records'][1]['action'])
