import json
from pathlib import Path
import tempfile
import unittest
import pandas as pd
from quran_vocab.media.ranking import rank_all
from quran_vocab.media.realize import realize_one
from quran_vocab.media.listening import load_listening,POLICY

SHA='a'*64;FH='b'*64;EH='c'*64


def fixtures():
    group=pd.DataFrame([{'Surah':1,'Ayah':1,'Word':1,'Segment':1,'Vocabulary ID':'book','Arabic':'كِتَاب',
        'English':'book','Morphology':'STEM','Quranic Word':'كِتَاب','SuffixCount':0,'PrefixCount':0,'VocabularySegmentCount':1,'Number':'S','Waqf Word Count':1},
        {'Surah':1,'Ayah':2,'Word':1,'Segment':1,'Vocabulary ID':'book','Arabic':'كِتَاب','English':'his book',
         'Morphology':'STEM','Quranic Word':'كِتَابُهُ','SuffixCount':1,'PrefixCount':0,'VocabularySegmentCount':1,'Number':'S','Waqf Word Count':1}])
    records=[]
    for _,r in group.iterrows():
        text='۞ '+r['Quranic Word']+' ۖ'
        records.append({'Surah':1,'Ayah':r.Ayah,'Word':1,'Waqf Word Count':1,
            'Context Before Arabic':'۞ ','Context Target Arabic':r['Quranic Word'],'Context After Arabic':' ۖ',
            'Context English':r.English,'Context Target Lexical Text':r['Quranic Word'],
            'Context Source Text':text,'Context Source Start':0,'Context Source End':len(text),
            'Context Target Start':2,'Context Target End':2+len(r['Quranic Word'])})
    context=pd.DataFrame(records).set_index(['Surah','Ayah','Word'])
    row=pd.Series({'Headword':'كِتَاب','POS':'N','Example Surah':1,'Example Ayah':1,'Example Word':1,
        'Example Segment':1,'Quranic Form':'كِتَاب','Example Reference':'1:1','Occurrence Gloss':'book',
        'Context Before Arabic':'۞ ','Context Target Arabic':'كِتَاب','Context After Arabic':' ۖ','Context English':'book',
        'Audio Path':'wbw/001_001_001.mp3','Audio URL':'https://audio.qurancdn.com/wbw/001_001_001.mp3'})
    proofs=[{'vocabulary_id':'book','coordinate':[1,a,1,1],'word_text':word,'decision':'match',
        'url':f'https://audio.qurancdn.com/wbw/001_00{a}_001.mp3','sha256':SHA,
        'finalize_manifest_sha256':FH,'evidence_manifest_sha256':EH,'reviewer':'synthetic oracle',
        'method':'human_listening','heard_complete_word':True,'boundary_observation':'complete synthetic word','mapping_decision':'fixture URL match','listened_at':'2026-12-03T10:00:00-05:00','evidence_refs':['fixture:listening'],
        'meaning_evidence_refs':['fixture:meaning-compatible']} for a,word in [(1,'كِتَاب'),(2,'كِتَابُهُ')]]
    return row,group,context,proofs

class Cache:
    def __init__(self):self.calls=[]
    def resolve(self,url,**kwargs):
        self.calls.append(url)
        if '001_001_001' in url:return {'status':'missing'}
        return {'status':'ready','sha256':SHA,'path':Path('/fixture/'+SHA+'.mp3'),'duration':1.2,'length_check':'declared-length'}

class MediaRealization(unittest.TestCase):
    def test_lower_tier_fallback_synchronizes_every_field(self):
        row,group,context,proofs=fixtures();cache=Cache()
        self.assertEqual(len(rank_all(group,row)),2)
        result=realize_one('book',row,group,context,cache,proofs,finalize_hash=FH,evidence_hash=EH,audio_required=True)
        self.assertTrue(result['fallback']);self.assertEqual(result['record']['Example Reference'],'1:2')
        self.assertEqual(result['record']['Quranic Form'],'كِتَابُهُ')
        self.assertEqual(result['record']['Occurrence Gloss'],'his book')
        self.assertEqual(result['record']['Context English'],'his book')
        self.assertEqual(len(cache.calls),2);self.assertIn('۞',result['record']['Context HTML'])
        self.assertEqual(result['media_filename'],SHA+'.mp3')

    def test_no_proof_or_stale_hash_never_claims_audio(self):
        row,group,context,proofs=fixtures();cache=Cache()
        result=realize_one('book',row,group,context,cache,[],finalize_hash=FH,evidence_hash=EH)
        self.assertEqual(result['audio_status'],'omitted_uncertified');self.assertEqual(cache.calls,[])
        with self.assertRaises(ValueError):realize_one('book',row,group,context,cache,[],finalize_hash=FH,evidence_hash=EH,audio_required=True)
        proofs[1]['sha256']='d'*64
        result=realize_one('book',row,group,context,cache,proofs,finalize_hash=FH,evidence_hash=EH)
        self.assertEqual(result['audio_status'],'omitted_uncertified')

    def test_listening_ledger_needs_attributed_bound_evidence(self):
        _,_,_,proofs=fixtures()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'ledger.json'
            path.write_text(json.dumps({'policy':POLICY,'records':proofs}))
            parsed,_=load_listening(path);self.assertEqual(len(parsed),2)
            proofs[0]['meaning_evidence_refs']=[];path.write_text(json.dumps({'policy':POLICY,'records':proofs}))
            with self.assertRaises(ValueError):load_listening(path)
