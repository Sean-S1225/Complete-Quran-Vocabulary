"""Offline realization: cache bytes + listened eligible occurrences drive one immutable record."""
from urllib.parse import urljoin,urlparse
import hashlib,json
from ..manifests import primitive
from ..context.render import context_html
from .ranking import rank_all
from .listening import proof_for

COORDINATE_COLUMNS=['Example Surah','Example Ayah','Example Word','Example Segment']


def coordinate(row):return tuple(int(row[key]) for key in COORDINATE_COLUMNS)


def primary_record(row):
    keep=['Quranic Form','Lexical Occurrence','Occurrence Gloss','Example Reference',*COORDINATE_COLUMNS,
          'Audio Path','Audio URL','Context Before Arabic','Context Target Arabic','Context After Arabic',
          'Context English','Waqf Word Count','Context Source Text','Context Source Start','Context Source End',
          'Context Target Start','Context Target End','Context Target Lexical Text','Context HTML']
    return {key:row[key] for key in keep if key in row}


def occurrence_record(source,context):
    record={key:context[key] for key in context.index if key.startswith('Context ') or key=='Waqf Word Count'}
    s,a,w,g=(int(source[key]) for key in ['Surah','Ayah','Word','Segment'])
    record.update({'Quranic Form':context['Context Target Lexical Text'],'Lexical Occurrence':source.Arabic,
        'Occurrence Gloss':source.English,'Example Reference':f'{s}:{a}',
        'Example Surah':s,'Example Ayah':a,'Example Word':w,'Example Segment':g,
        'Audio Path':f'wbw/{s:03d}_{a:03d}_{w:03d}.mp3'})
    record['Audio URL']=urljoin('https://audio.qurancdn.com/',record['Audio Path'])
    record['Context HTML']=context_html(record)
    return record


def realize_one(vocabulary_id,row,group,context_lookup,cache,proofs,*,finalize_hash,evidence_hash,audio_required=False,max_attempts=20):
    if type(max_attempts) is not int or max_attempts<1:raise ValueError('Positive audio attempt budget required')
    primary=primary_record(row);failures=[]
    ranked=rank_all(group,row)
    selected=coordinate(row)
    order=[selected]+[tuple(int(source[key]) for key in ['Surah','Ayah','Word','Segment']) for _,source in ranked.iterrows()
                      if tuple(int(source[key]) for key in ['Surah','Ayah','Word','Segment'])!=selected]
    provenance={'planned_coordinate':list(selected),'candidate_count':len(group),'ranking_policy':'full-preference-v1',
                'candidate_order_sha256':hashlib.sha256(json.dumps(order).encode()).hexdigest(),
                'max_attempts':max_attempts,'considered_candidates':0,'skipped_uncertified':0,'attempts':0}
    def finish(result,reason):
        return {**result,**provenance,'exhaustion_reason':reason,
                'realized_coordinate':list(coordinate(result['record'])),
                'planned_record_sha256':hashlib.sha256(json.dumps(primitive(primary),sort_keys=True).encode()).hexdigest(),
                'realized_record_sha256':hashlib.sha256(json.dumps(primitive(result['record']),sort_keys=True).encode()).hexdigest()}

    relevant=[proof for proof in proofs if proof.get('vocabulary_id')==vocabulary_id and proof.get('decision')=='match']
    # No ledger means no probes/downloads and no invented listening evidence.
    if relevant:
        by_coordinate=group.set_index(['Surah','Ayah','Word','Segment'],drop=False,verify_integrity=True)
        for candidate in order:
            provenance['considered_candidates']+=1
            if candidate not in by_coordinate.index:raise ValueError('Candidate escaped vocabulary identity')
            source=by_coordinate.loc[candidate];ctx=context_lookup.loc[candidate[:3]]
            record=occurrence_record(source,ctx)
            applicable=proof_for(relevant,vocabulary_id,candidate,record['Quranic Form'],finalize_hash,evidence_hash)
            if not applicable:provenance['skipped_uncertified']+=1
            for proof in applicable:
                if provenance['attempts']>=max_attempts:break
                provenance['attempts']+=1
                audio=cache.resolve(proof['url'],allow_download=False)
                if audio['status']!='ready' or audio.get('sha256')!=proof['sha256']:
                    failures.append({'coordinate':list(candidate),'url':proof['url'],'status':audio['status'],
                                     'reason':'cache/approved-byte mismatch'});continue
                record['Audio URL']=proof['url']
                record['Audio Path']=urlparse(proof['url']).path.lstrip('/')
                return finish({'vocabulary_id':vocabulary_id,'record':record,'audio_status':'listened_match',
                        'audio_sha256':audio['sha256'],'media_filename':audio['sha256']+'.mp3',
                        'cache_path':str(audio['path']),'duration':audio['duration'],
                        'length_check':audio['length_check'],'audio_source_url':proof['url'],
                        'listening_proof':proof,'fallback':candidate!=selected,'failures':failures},None)
    else:
        provenance['skipped_uncertified']=len(group)
    reason='no_applicable_listening_evidence' if not relevant else ('attempt_limit' if provenance['attempts']>=max_attempts else 'eligible_audio_unavailable')
    if audio_required:raise ValueError(f'No listened, meaning-compatible validated audio for {vocabulary_id}')
    return finish({'vocabulary_id':vocabulary_id,'record':primary,'audio_status':'omitted_uncertified',
            'audio_sha256':None,'media_filename':None,'cache_path':None,'fallback':False,'failures':failures},reason)
