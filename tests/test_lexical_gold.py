"""Regression oracles approved in docs/LEXICAL_POLICY.md; no new production glosses."""
import copy
import unittest
import pandas as pd
from quran_vocab.lexicon.selection import (POLICY_VERSION,bind_entry,exact_key,assess_candidate,
    morphology_signature,resolve_lexical_fields,validate_acceptance)

SNAPSHOT='synthetic-dictionary-v1'


def row(key='book',citation='كِتَاب',pos=None,root='كتب',participle=False,kind=''):
    return pd.Series({'QAC Lemma':citation,'Root':root,'POS':pos or ['N'],
                      'IsParticiple':participle,'ParticipleType':kind},name=key)


def occurrences(key='book',gloss='book',count=1,multi=False):
    return pd.DataFrame([{'Vocabulary ID':key,'Surah':1,'Ayah':1,'Word':index+1,'Segment':1,
        'Arabic':'كِتَاب','English':gloss,'Morphology':'STEM|POS:N|LEM:ktAb|ROOT:ktb',
        'Occurrence Tier':index%3,'VocabularySegmentCount':2 if multi else 1}
        for index in range(count)])


def manual(key='book',reviewed=False,head='',plural='',definition=''):
    return pd.DataFrame([{'Vocabulary ID':key,'Manual Headword':head,'Manual Plural':plural,
        'Manual Definition':definition,'Manual Notes':'original note','Reviewed':reviewed}]).set_index('Vocabulary ID')


def book_entry():
    return {'word':'كتاب','pos':'noun','lang_code':'ar','forms':[
        {'form':'كِتَاب','tags':['canonical']},{'form':'كُتُب','tags':['plural']}],
        'senses':[{'glosses':['book']} ]}


def accepted(candidate,source,occ):
    morph=morphology_signature(source,occ)
    return {'vocabulary_id':source.name,'policy_version':POLICY_VERSION,'snapshot_hash':SNAPSHOT,
        'morphology':morph,'entry_id':candidate['id'],'entry_content_hash':candidate['content_hash'],
        'citation':candidate['canonical_forms'][0],'sense_ids':[candidate['senses'][0]['id']],
        'plural_form_ids':[candidate['plural_forms'][0]['id']] if candidate['plural_forms'] else [],
        'entry_analysis':morph,'adjudicator':'synthetic oracle only','evidence_refs':['fixture:book'],
        'plural_relation_evidence':['fixture:entry-wide relation']}

class LexicalGold(unittest.TestCase):
    def test_named_wrong_headwords_cannot_match_citation(self):
        fixtures=[('qaAnit','قَانِت','قُنَّة'),('kita`biY','كِتَٰبِى','كُتُبِيّ'),
            ('wa`liday','وَٰلِدَي','وَلَد'),('Hunayon','حُنَيْن','حَنِين'),
            ('Eimora`n','عِمْرَٰن','عُمْرَان'),('yasotaEotibu','يَسْتَعْتِبُ','عَتَبَ'),
            ('>aTohar','أَطْهَر','طَاهِر'),('mula`qiy','مُلَٰقِي','مُلْقًى'),
            ('muxal~afuwn','مُخَلَّفُون','مُخَلِّفٌ'),('m~ugoraquwn','مُّغْرَقُون','مُغْرِقٌ'),
            ('xa`liq','خَٰلِق','خَلْق'),('galoY','غَلْى','غُلّ'),('xizoY','خِزْى','خَزّ')]
        for key,citation,wrong in fixtures:
            with self.subTest(key=key):
                source=row(key,citation);candidate=bind_entry({'word':wrong,'pos':'noun','senses':[{'glosses':['wrong']} ]},SNAPSHOT)
                result=assess_candidate(source,candidate,morphology_signature(source,occurrences(key)))
                self.assertEqual(result['status'],'rejected')
                self.assertIn('canonical_citation_mismatch',result['reasons'])

    def test_preserve_vowels_endings_hamza_and_shadda(self):
        self.assertNotEqual(exact_key('حُنَيْن'),exact_key('حَنِين'))
        self.assertNotEqual(exact_key('عَتَبَ'),exact_key('عَتْب'))
        self.assertNotEqual(exact_key('غَلْى'),exact_key('غَلْي'))
        self.assertNotEqual(exact_key('أَمْر'),exact_key('اَمْر'))
        self.assertEqual(exact_key('خَٰلِق'),exact_key('خَالِق'))
        self.assertNotEqual(exact_key('مُّقَرَّب'),exact_key('مُقَرَّب'))
        self.assertEqual(exact_key('مُّقَرَّب',qac_recitation=True),exact_key('مُقَرَّب'))

    def test_positive_bound_sense_and_broken_plural(self):
        source=row();occ=occurrences();candidate=bind_entry(book_entry(),SNAPSHOT)
        record=accepted(candidate,source,occ)
        work=resolve_lexical_fields(source.to_frame().T,manual(),occ,{exact_key('كِتَاب'):[candidate]},SNAPSHOT,{'book':record})
        self.assertEqual(work.loc['book','Headword'],'كِتَاب')
        self.assertEqual(work.loc['book','Definition'],'book')
        self.assertEqual(work.loc['book','Plural'],'كُتُب')
        self.assertEqual(work.loc['book','Accepted Entry ID'],candidate['id'])
        self.assertTrue(work.loc['book','Auto QA Flag']) # context/audio still unverified

    def test_foreign_entry_sense_plural_and_stale_references_fail(self):
        source=row();occ=occurrences();candidate=bind_entry(book_entry(),SNAPSHOT)
        other=book_entry();other['senses']=[{'glosses':['school']}];other['forms'][1]['form']='كَتَاتِيب'
        foreign=bind_entry(other,SNAPSHOT)
        self.assertNotEqual(candidate['id'],foreign['id'])
        record=accepted(candidate,source,occ)
        mutations=[{'sense_ids':[foreign['senses'][0]['id']]},{'plural_form_ids':[foreign['plural_forms'][0]['id']]},
                   {'snapshot_hash':'changed'},{'vocabulary_id':'another'},{'entry_content_hash':'stale'},
                   {'evidence_refs':[]},{'entry_analysis':{'root':'غير'}}]
        for mutation in mutations:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_acceptance('book',{**record,**mutation},source,record['morphology'],[candidate,foreign],SNAPSHOT)

    def test_form_of_sense_is_not_a_lexical_definition(self):
        entry=book_entry();entry['senses'][0]['form_of']=[{'word':'another'}]
        candidate=bind_entry(entry,SNAPSHOT);source=row();occ=occurrences();record=accepted(candidate,source,occ)
        with self.assertRaises(ValueError):validate_acceptance('book',record,source,record['morphology'],[candidate],SNAPSHOT)

    def test_explicit_morphology_and_proper_name_conflicts(self):
        source=row('p','مُقَرَّب',['ADJ'],'قرب',True,'Passive')
        morph={'root':'قرب','derived_forms':['II'],'participle':True,'participle_type':'Passive','pos':['ADJ']}
        c=bind_entry({'word':'مُقَرَّب','pos':'adj'},SNAPSHOT)
        result=assess_candidate(source,c,morph,adjudicated_analysis={**morph,'participle_type':'Active'})
        self.assertIn('participle_type_conflict',result['reasons'])
        self.assertEqual(assess_candidate(source,c,morph)['status'],'unresolved')
        result=assess_candidate(source,c,morph,adjudicated_analysis={**morph,'derived_forms':['I']})
        self.assertIn('derived_forms_conflict',result['reasons'])
        source=row('name','حُنَيْن',['PN'],'');c=bind_entry({'word':'حُنَيْن','pos':'noun'},SNAPSHOT)
        self.assertIn('proper_name_conflict',assess_candidate(source,c,{'root':'','participle':False})['reasons'])

    def test_no_acceptance_never_promotes_fuzzy_or_contextual_glosses(self):
        for key,gloss,count in [('xa`liq','creation',1),('labiva','and not he delayed',30),('walada','he was born; Allah has begotten',9),('lie','to live',1)]:
            source=row(key);occ=occurrences(key,gloss,count,multi=True)
            work=resolve_lexical_fields(source.to_frame().T,manual(key),occ,{},SNAPSHOT)
            self.assertEqual(work.loc[key,'Definition'],'')
            self.assertEqual(work.loc[key,'Plural'],'')
            self.assertEqual(len(work.loc[key,'Raw Word Gloss Evidence']),count)
            self.assertEqual(work.loc[key,'All Tier Word Gloss Counts'][gloss],count)
            self.assertIn('multi_segment_word_gloss_allocation_unresolved',work.loc[key,'Review Reasons'])

    def test_corrupt_manual_values_quarantined_even_unreviewed(self):
        source=row('s~aAhirap','سَاهِرَة');occ=occurrences(source.name)
        for reviewed in [True,False]:
            original=manual(source.name,reviewed,'سَاهِرَةة',':skip','earth سَاهresurrection')
            before=original.copy(deep=True)
            work=resolve_lexical_fields(source.to_frame().T,original,occ,{},SNAPSHOT)
            pd.testing.assert_frame_equal(original,before)
            self.assertEqual(work.iloc[0]['Headword'],'سَاهِرَة')
            self.assertEqual(work.iloc[0]['Definition'],'')
            self.assertEqual(work.iloc[0]['Plural'],'')
            self.assertEqual(len(work.iloc[0]['Manual Quarantine']),3)
            self.assertEqual(work.iloc[0]['Legacy Manual Record']['Manual Plural'],':skip')

    def test_healthy_legacy_values_are_only_unconfirmed_previews(self):
        source=row();occ=occurrences(gloss='None');m=manual(reviewed=True,head='كِتَاب',definition='book')
        work=resolve_lexical_fields(source.to_frame().T,m,occ,{},SNAPSHOT)
        self.assertEqual(work.iloc[0]['Definition'],'book')
        self.assertFalse(work.iloc[0]['Reviewed'])
        self.assertTrue(work.iloc[0]['Legacy Reviewed'])
        self.assertEqual(work.iloc[0]['Lexical Field Status']['definition'],'legacy_manual_pending_confirmation')
        self.assertEqual(work.iloc[0]['Raw Word Gloss Evidence'][0]['word_gloss'],'None')

    def test_retrieval_retains_same_citation_entries_and_excludes_inflections(self):
        import tempfile,json
        from pathlib import Path
        from quran_vocab.lexicon.selection import retrieve_citations
        first=book_entry();second=copy.deepcopy(first);second['senses']=[{'glosses':['school']}]
        inflection=copy.deepcopy(first);inflection['forms']=[{'form':'كَاتِب','tags':['canonical']},{'form':'كِتَاب','tags':['dual']}]
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'dictionary.jsonl'
            path.write_text('\n'.join(json.dumps(entry,ensure_ascii=False) for entry in [first,second,inflection]))
            index=retrieve_citations(row().to_frame().T,path,SNAPSHOT)
        self.assertEqual(len(index[exact_key('كِتَاب')]),2)
        self.assertEqual(len({entry['id'] for entry in index[exact_key('كِتَاب')]}),2)

    def test_case_or_dual_forms_and_foreign_citation_rejected(self):
        source=row();occ=occurrences()
        for tag in ['dual','genitive','construct','singular']:
            entry=book_entry();entry['forms'][1]['tags'].append(tag)
            candidate=bind_entry(entry,SNAPSHOT);record=accepted(candidate,source,occ)
            with self.subTest(tag=tag),self.assertRaises(ValueError):
                validate_acceptance('book',record,source,record['morphology'],[candidate],SNAPSHOT)
        entry=book_entry();entry['forms'].append({'form':'كَاتِب','tags':['canonical']})
        candidate=bind_entry(entry,SNAPSHOT);record=accepted(candidate,source,occ);record['citation']='كَاتِب'
        with self.assertRaises(ValueError):validate_acceptance('book',record,source,record['morphology'],[candidate],SNAPSHOT)

    def test_untyped_relation_gloss_also_rejected(self):
        entry=book_entry();entry['senses']=[{'glosses':['verbal noun of another word']}]
        source=row();occ=occurrences();candidate=bind_entry(entry,SNAPSHOT);record=accepted(candidate,source,occ)
        with self.assertRaises(ValueError):validate_acceptance('book',record,source,record['morphology'],[candidate],SNAPSHOT)

    def test_candidate_order_is_stable_by_bound_id(self):
        source=row();occ=occurrences()
        first=bind_entry(book_entry(),SNAPSHOT)
        other=book_entry();other['senses']=[{'glosses':['school']}];second=bind_entry(other,SNAPSHOT)
        a=resolve_lexical_fields(source.to_frame().T,manual(),occ,{exact_key('كِتَاب'):[first,second]},SNAPSHOT)
        b=resolve_lexical_fields(source.to_frame().T,manual(),occ,{exact_key('كِتَاب'):[second,first]},SNAPSHOT)
        self.assertEqual(a.iloc[0]['Candidate Assessments'],b.iloc[0]['Candidate Assessments'])
        self.assertEqual([entry['id'] for entry in a.iloc[0]['Dictionary Candidate Evidence']],sorted([first['id'],second['id']]))
