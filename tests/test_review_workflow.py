import copy,json,tempfile,unittest
from pathlib import Path
import pandas as pd
from quran_vocab.review.decisions import (new_store, fingerprint, decision_state, apply_decisions,
    record_proposal, load_store, save_store, strict_json)
from quran_vocab.manifests import write_json


def fixture():
    row={'Headword':'كِتَاب','Definition':'book','Plural':'كُتُب','Headword Source':'source','Definition Source':'source','Plural Source':'source',
         'Morphology Signature':{'root':'كتب','pos':['N']},'Raw Word Gloss Evidence':[{'coordinate':[2,2,2,1],'word_gloss':'the Book','lexical_form':'كِتَاب'}],
         'Dictionary Candidate Evidence':[{'id':'entry1','senses':['book']}],'Lexical Policy Version':'v1',
         'Frequency Rank':1,'Lexical Field Status':{},'Review Reasons':[],'Reviewed':True,'Auto QA Flag':False,'Release Ready':False}
    rows=[{'Vocabulary ID':'a','Manual Headword':'كِتَاب','Manual Definition':'book','Manual Plural':'','Reviewed':'True','Manual Notes':'line\nNone'},
          {'Vocabulary ID':'old','Manual Headword':':skip','Reviewed':'False'}]
    mapping=[{'Old Vocabulary ID':'a','New Vocabulary IDs':'["a"]','Disposition':'unchanged','Requires Identity Review':'False'},
             {'Old Vocabulary ID':'old','New Vocabulary IDs':'[]','Disposition':'retired','Requires Identity Review':'True'}]
    return pd.DataFrame([row],index=['a']),new_store(rows,mapping,['a'])


def proposal(row,field='definition',mode='replace',value='a book'):
    return {'vocabulary_id':'a','field':field,'decision':{'mode':mode,'value':value,
        'evidence_fingerprint':fingerprint('a',row,field,mode),'reviewer':'human-fixture',
        'reviewed_at':'2026-12-03T12:00:00-05:00','evidence_refs':['test://established-fixture']}}


class ReviewWorkflow(unittest.TestCase):
    def test_lossless_retirement_no_legacy_approval_and_content_sensitive_expiry(self):
        frame,store=fixture();row=frame.loc['a']
        self.assertEqual(store['legacy_archive']['a']['Manual Notes'],'line\nNone')
        self.assertEqual(store['legacy_archive']['old']['Manual Headword'],':skip')
        self.assertEqual(decision_state(store,'a',row,'definition'),'unreviewed')
        store=record_proposal(store,frame,proposal(row))
        self.assertEqual(decision_state(store,'a',row,'definition'),'accepted')
        rank=row.copy();rank['Frequency Rank']=50;rank['Tags']='NewTag'
        self.assertEqual(decision_state(store,'a',rank,'definition'),'accepted')
        changed=row.copy();changed['Raw Word Gloss Evidence']=[{'word_gloss':'changed evidence'}]
        self.assertEqual(decision_state(store,'a',changed,'definition'),'stale_evidence')
        output=apply_decisions(frame,store)
        self.assertEqual(output.loc['a','Definition'],'a book')
        self.assertFalse(output.loc['a','Reviewed']);self.assertTrue(output.loc['a','Auto QA Flag'])
        self.assertFalse(output.loc['a','Release Ready'])

    def test_tristate_accept_as_is_suppression_and_required_fields(self):
        frame,store=fixture();row=frame.loc['a']
        store=record_proposal(store,frame,proposal(row,'plural','suppress',''))
        self.assertEqual(apply_decisions(frame,store).loc['a','Plural'],'')
        self.assertEqual(apply_decisions(frame,store).loc['a','Lexical Field Status']['plural'],'accepted_absent')
        for field in ['headword','definition']:
            with self.assertRaises(ValueError):record_proposal(store,frame,proposal(row,field,'suppress',''))
        no_plural=frame.copy();no_plural.at['a','Plural']=''
        with self.assertRaises(ValueError):record_proposal(store,no_plural,proposal(no_plural.loc['a'],'plural','inherit',''))
        store=record_proposal(store,frame,proposal(row,'headword','inherit',''))
        altered=row.copy();altered['Headword']='قِتَاب'
        self.assertEqual(decision_state(store,'a',altered,'headword'),'stale_evidence')
        # Explicit supported replacement need not expire for unrelated automatic output changes.
        store=record_proposal(store,frame,proposal(row))
        altered=row.copy();altered['Definition']='different automatic suggestion'
        self.assertEqual(decision_state(store,'a',altered,'definition'),'accepted')

    def test_integrity_never_bypassed_and_unknown_or_boolean_decisions_fail(self):
        frame,store=fixture();row=frame.loc['a']
        for field,value in [('headword',':skip'),('headword','كِتَابب'),('definition','كتاب'),('definition','<b>book</b>')]:
            with self.assertRaises(ValueError):record_proposal(store,frame,proposal(row,field,'replace',value))
        repeated=proposal(row,'headword','replace','كِتَابب')
        repeated['decision']['integrity_adjudication']={'suspicious_terminal_base_repeat':['test://human-repeat-adjudication']}
        self.assertEqual(decision_state(record_proposal(store,frame,repeated),'a',row,'headword'),'accepted')
        geminated=proposal(row,'headword','replace','اللَّه')
        self.assertEqual(decision_state(record_proposal(store,frame,geminated),'a',row,'headword'),'accepted')
        for mutation in [lambda p:p.update(decision=True),lambda p:p['decision'].update(evidence_refs=[]),lambda p:p.update(vocabulary_id='retired')]:
            p=proposal(row);mutation(p)
            with self.assertRaises((ValueError,TypeError)):record_proposal(store,frame,p)
        invalid=row.copy();invalid['Definition']=''
        with self.assertRaises(ValueError):record_proposal(store,pd.DataFrame([invalid],index=['a']),proposal(invalid,'definition','inherit',''))

    def test_cas_immutable_history_duplicate_keys_and_archive_protection(self):
        frame,store=fixture()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'working.json';write_json(path,store);original=path.read_bytes();_,rev=load_store(path)
            from unittest.mock import patch
            with patch.object(Path,'read_bytes',return_value=original) as reader:
                loaded,loaded_revision=load_store(path)
                self.assertEqual(loaded_revision,rev);self.assertEqual(loaded,store);reader.assert_called_once()
            updated=record_proposal(store,frame,proposal(frame.loc['a']))
            newrev=save_store(path,updated,rev)
            self.assertNotEqual(newrev,rev)
            self.assertEqual((path.with_name(path.name+'.history')/(rev+'.json')).read_bytes(),original)
            with self.assertRaises(ValueError):save_store(path,store,rev)
            modified=copy.deepcopy(updated);modified['legacy_archive'].clear()
            with self.assertRaises(ValueError):save_store(path,modified,newrev)
            with self.assertRaises(ValueError):save_store(path,store,newrev)
            lock=path.with_name(path.name+'.lock');lock.touch()
            with self.assertRaises(FileExistsError):save_store(path,updated,newrev)
            lock.unlink();self.assertEqual(load_store(path)[1],newrev)
            (path.with_name(path.name+'.history')/(newrev+'.json')).write_text('interrupted backup')
            with self.assertRaises(ValueError):save_store(path,updated,newrev)
            self.assertEqual(load_store(path)[1],newrev)
            dup=Path(directory)/'duplicate.json';dup.write_text('{"records":1,"records":2}')
            with self.assertRaises(ValueError):strict_json(dup)

    def test_queue_confirms_only_current_three_field_reviews_and_keeps_retired_rows(self):
        import csv
        from quran_vocab.review.pipeline import prepare
        from quran_vocab.pipeline import digest
        frame,fixture_store=fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);final=root/'final';evidence=root/'evidence';final.mkdir();evidence.mkdir()
            legacy=root/'legacy.csv'
            fields=list(fixture_store['legacy_archive']['a'])
            with legacy.open('w',newline='',encoding='utf-8-sig') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(fixture_store['legacy_archive'].values())
            pd.DataFrame([{'Old Vocabulary ID':'a','New Vocabulary ID':'a','Disposition':'retain'},
                          {'Old Vocabulary ID':'old','New Vocabulary ID':'','Disposition':'exclude-bound'}]).to_csv(evidence/'identity_occurrences.csv',index=False)
            write_json(evidence/'complete.json',{})
            write_json(evidence/'manifest.json',{'profile':'corrected-v1','output_hashes':{'identity_occurrences.csv':digest(evidence/'identity_occurrences.csv')}})
            def publish():
                frame.to_pickle(final/'review_candidates.pkl');write_json(final/'complete.json',{})
                write_json(final/'manifest.json',{'profile':'review-candidates-v1','upstream_manifest_sha256':digest(evidence/'manifest.json'),
                    'source_hashes':{'manual_lexeme_review.csv':digest(legacy)},'output_hashes':{'review_candidates.pkl':digest(final/'review_candidates.pkl')}})
            publish()
            initial=prepare(final,evidence,legacy,root/'q1')
            self.assertEqual(initial['legacy_confirmed'],0);self.assertEqual(initial['legacy_retired'],1)
            store,_=load_store(root/'q1/result/review-store.json')
            for field,mode,value in [('headword','inherit',''),('definition','replace','a book'),('plural','suppress','')]:
                store=record_proposal(store,frame,proposal(frame.loc['a'],field,mode,value))
            working=root/'working.review.json';write_json(working,store)
            current=prepare(final,evidence,legacy,root/'q2',working)
            self.assertEqual(current['legacy_confirmed'],1)
            frame.at['a','Raw Word Gloss Evidence']=[{'word_gloss':'materially changed'}];publish()
            stale=prepare(final,evidence,legacy,root/'q3',working)
            self.assertEqual(stale['legacy_confirmed'],0)
            self.assertEqual(stale['field_states']['definition'],{'stale_evidence':1})

if __name__=='__main__':unittest.main()
