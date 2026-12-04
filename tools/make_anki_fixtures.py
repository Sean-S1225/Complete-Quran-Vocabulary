"""Synthetic packages for actual Anki backend tests. No source text/audio reused."""
import argparse
from pathlib import Path
import pandas as pd
from quran_vocab.pipeline import digest
from quran_vocab.manifests import write_json
from quran_vocab.anki.package import run_package


def stage(path,manifest):
    path.mkdir(parents=True);write_json(path/'complete.json',{'status':'complete'});write_json(path/'manifest.json',manifest)


def make(root):
    for version in ['a','b']:
        finalized=root/version/'final';media=root/version/'media'
        finalized.mkdir(parents=True)
        rows=[];realized={}
        for i,key in enumerate(['a','b','<in~','suspended','filtered','priorreviewreset'],1):
            rank=i if version=='a' else {'a':999,'b':1,'<in~':2,'suspended':3,'filtered':4,'priorreviewreset':5}[key]
            rows.append({'Vocabulary ID':key,'Headword':'كِتَاب','Plural':'','Definition':f'{version}: synthetic preview',
                         'Root':'كتب','POS':'N','Frequency':10,'Frequency Rank':rank,'Observed Forms':'كِتَاب',
                         'Headword Source':'Synthetic fixture','Definition Source':'Synthetic fixture','Auto QA Flag':True,'Tags':'CompleteQuranVocabulary NeedsReview'})
            realized[key]={'vocabulary_id':key,'record':{'Context HTML':'<span class="context-target">كِتَاب</span>',
                            'Context English':'synthetic word support','Example Reference':'1:1'},
                           'audio_status':'omitted_uncertified','media_filename':None}
        final=pd.DataFrame(rows).set_index('Vocabulary ID');final.to_pickle(finalized/'review_candidates.pkl')
        write_json(finalized/'complete.json',{'status':'complete'})
        write_json(finalized/'manifest.json',{'profile':'review-candidates-v1','output_hashes':{'review_candidates.pkl':digest(finalized/'review_candidates.pkl')}})
        media.mkdir();write_json(media/'realized.json',{'notes':realized});write_json(media/'complete.json',{'status':'complete'})
        write_json(media/'manifest.json',{'profile':'realized-v1','finalize_manifest_sha256':digest(finalized/'manifest.json'),
                   'output_hashes':{'realized.json':digest(media/'realized.json')}})
        run_package(finalized,media,root/version/'package',experimental=True)
    print('Synthetic fixture packages created')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args();make(args.output.resolve())
