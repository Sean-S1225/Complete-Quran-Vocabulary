"""Offline audio realization and listening queue; no acquisition or permission assumption."""
import json
from pathlib import Path
import pandas as pd
from ..artifacts import stage_output
from ..pipeline import digest
from ..manifests import load_stage,write_json,primitive,runtime_stamp
from .listening import load_listening,POLICY
from .validated import MediaCache
from .realize import realize_one,coordinate


def run_media(root,evidence,finalized,output,cache_dir,*,listening_ledger=None,audio_required=False):
    root,evidence,finalized,output,cache_dir=map(lambda p:Path(p).resolve(),[root,evidence,finalized,output,cache_dir])
    stamp=runtime_stamp()
    fm,fh=load_stage(finalized,'review-candidates-v1',required=['review_candidates.pkl','context_map.pkl']);em,eh=load_stage(evidence,'corrected-v1',required=['vocabulary_occurrences_frozen.pkl'])
    if fm['upstream_manifest_sha256']!=eh:raise ValueError('Final/evidence chain mismatch')
    if digest(root/'QF_Database.csv')!=fm['source_hashes']['QF_Database.csv']:raise ValueError('QF metadata changed')
    proofs,proof_hash=load_listening(listening_ledger)
    for proof in proofs:
        if proof['decision']=='match' and (proof['finalize_manifest_sha256']!=fh or proof['evidence_manifest_sha256']!=eh):
            raise ValueError('Stale listening/meaning evidence')
    # File checks precede trusted local pickle reads.
    final=pd.read_pickle(finalized/'review_candidates.pkl')
    if any(proof.get('vocabulary_id') not in final.index for proof in proofs):raise ValueError('Listening record for absent identity')
    context=pd.read_pickle(finalized/'context_map.pkl').set_index(['Surah','Ayah','Word'],verify_integrity=True)
    occurrences=pd.read_pickle(evidence/'vocabulary_occurrences_frozen.pkl')
    columns=['Vocabulary ID','Surah','Ayah','Word','Segment','Arabic','English','SuffixCount','PrefixCount',
             'VocabularySegmentCount','Number','Occurrence Tier','Clean Occurrence']
    occurrences=occurrences[[c for c in columns if c in occurrences]].copy()
    counts=context[['Waqf Word Count','Context Target Lexical Text']].reset_index().rename(columns={'Context Target Lexical Text':'Quranic Word'})
    occurrences=occurrences.merge(counts,on=['Surah','Ayah','Word'],validate='many_to_one')
    groups={key:group for key,group in occurrences.groupby('Vocabulary ID')}
    cache=MediaCache(cache_dir)
    qf=pd.read_csv(root/'QF_Database.csv',keep_default_na=False).set_index(['Surah','Ayah','Word'],verify_integrity=True)
    protected=[*list(finalized.iterdir()),*list(evidence.iterdir()),root/'manual_lexeme_review.csv',cache_dir]
    if listening_ledger:protected.append(Path(listening_ledger))
    with stage_output(output,protected) as work:
        realized={};queue=[];failures=[]
        for key,row in final.iterrows():
            item=realize_one(key,row,groups.get(key,pd.DataFrame()),context,cache,proofs,
                             finalize_hash=fh,evidence_hash=eh,audio_required=audio_required)
            realized[key]=primitive(item)
            coord=coordinate(row);provider=str(qf.loc[coord[:3],'Audio'])
            queue.append({'vocabulary_id':key,'coordinate':list(coord),'word_text':row['Quranic Form'],
                'url':None,'planned_url':row['Audio URL'],'provider_url':'https://audio.qurancdn.com/'+provider.lstrip('/'),
                'paths_disagree':provider.lstrip('/')!=row['Audio Path'],'frequency_rank':int(row['Frequency Rank']),
                'method':None,'heard_complete_word':False,'boundary_observation':None,'mapping_decision':None,'reviewer':None,'listened_at':None,'decision':'unverified','sha256':None,
                'evidence_refs':[],'meaning_evidence_refs':[],
                'finalize_manifest_sha256':fh,'evidence_manifest_sha256':eh})
            if item['audio_status']!='listened_match':failures.append({'vocabulary_id':key,'status':item['audio_status'],'failures':item['failures']})
        write_json(work/'realized.json',{'schema_version':1,'notes':realized})
        write_json(work/'listening_queue.json',{'policy':POLICY,'records':queue})
        # Deterministic stratification for human gold work: no fabricated certifications.
        indices=set(range(min(25,len(queue))))
        rare=final.sort_values(['Frequency','Frequency Rank']).head(20).index
        for i,record in enumerate(queue):
            if record['vocabulary_id'] in rare or tuple(record['coordinate'][:2]) in {(2,181),(8,6),(13,37),(37,130)}:
                indices.add(i)
        indices.update([i for i,record in enumerate(queue) if record['paths_disagree']][:20])
        for pos in ['V','N','PN','PRON','ADJ']:
            ids=set(final.loc[final.POS.str.split(', ').map(lambda values:pos in values)].head(15).index)
            indices.update(i for i,r in enumerate(queue) if r['vocabulary_id'] in ids)
        write_json(work/'gold_listening_queue.json',{'policy':POLICY,'records':[queue[i] for i in sorted(indices)],'certified':False})
        write_json(work/'audio_failures.json',failures)
        if load_stage(finalized,'review-candidates-v1')[1]!=fh or load_stage(evidence,'corrected-v1')[1]!=eh:raise ValueError('Parent stage changed')
        if listening_ledger and digest(listening_ledger)!=proof_hash:raise ValueError('Listening ledger changed')
        if digest(root/'QF_Database.csv')!=fm['source_hashes']['QF_Database.csv']:raise ValueError('QF metadata changed during media stage')
        if runtime_stamp()!=stamp:raise ValueError('Runtime changed during media realization')
        manifest={'runtime':stamp,'source_qf_sha256':fm['source_hashes']['QF_Database.csv'],'schema_version':1,'profile':'realized-v1','finalize_manifest_sha256':fh,
            'evidence_manifest_sha256':eh,'listening_ledger_sha256':proof_hash,'mode':'audio-required' if audio_required else 'omit-unverified',
            'notes':len(realized),'listened_audio':sum(r['audio_status']=='listened_match' for r in realized.values()),
            'fallback_count':sum(r['fallback'] for r in realized.values()),'release_ready':False,'network_used':False,
            'output_hashes':{p.name:digest(p) for p in work.iterdir() if p.is_file()}}
        write_json(work/'manifest.json',manifest)
    return manifest
