"""Explicit listening/meaning evidence; no automated certification of spoken identity."""
from datetime import datetime
import hashlib,json,re
from pathlib import Path

POLICY='word-audio-listening-v1'


def load_listening(path):
    if path is None:return [],None
    def unique(pairs):
        value={}
        for key,item in pairs:
            if key in value:raise ValueError('Duplicate listening-ledger key')
            value[key]=item
        return value
    content=Path(path).read_bytes();ledger=json.loads(content.decode('utf-8-sig'),object_pairs_hook=unique)
    if ledger.get('policy')!=POLICY or not isinstance(ledger.get('records'),list):raise ValueError('Invalid listening policy/schema')
    records=ledger['records'];seen=set()
    for record in records:
        coordinate=record.get('coordinate',[])
        if len(coordinate)!=4 or any(type(number) is not int or number<1 for number in coordinate):raise ValueError('Invalid listening coordinate')
        key=(record.get('vocabulary_id'),tuple(coordinate),record.get('url'))
        if key in seen:raise ValueError('Conflicting/repeated listening record')
        seen.add(key)
        if record.get('decision') not in {'match','mismatch','unverified'}:raise ValueError('Invalid listening decision')
        if record['decision']=='match':
            required=['mapping_decision','boundary_observation','url','reviewer','listened_at','word_text','evidence_refs','meaning_evidence_refs','finalize_manifest_sha256','evidence_manifest_sha256']
            if any(not record.get(field) for field in required):raise ValueError('Listening approval lacks attributed evidence')
            if not re.fullmatch('[0-9a-f]{64}',record.get('sha256','')):raise ValueError('Listening approval lacks byte hash')
            for field in ['url','reviewer','listened_at','word_text','mapping_decision','boundary_observation','finalize_manifest_sha256','evidence_manifest_sha256']:
                if not isinstance(record[field],str) or not record[field].strip():raise ValueError('Listening observation/attribution must be text')
            if record.get('method')!='human_listening' or record.get('heard_complete_word') is not True:raise ValueError('Human complete-word listening must be observed')
            for field in ['evidence_refs','meaning_evidence_refs']:
                if not isinstance(record[field],list) or not record[field] or any(not isinstance(ref,str) or not ref.strip() for ref in record[field]):raise ValueError('Empty/invalid evidence reference')
            date=datetime.fromisoformat(record['listened_at'])
            if date.tzinfo is None:raise ValueError('Listening timestamp requires timezone')
            if not isinstance(record['evidence_refs'],list) or not isinstance(record['meaning_evidence_refs'],list):raise ValueError('Evidence references must be lists')
    return records,hashlib.sha256(content).hexdigest()


def proof_for(records,vocabulary_id,coordinate,word,finalize_hash,evidence_hash):
    return [r for r in records if r['vocabulary_id']==vocabulary_id and r['coordinate']==list(coordinate)
            and r['decision']=='match' and r['word_text']==word
            and r['finalize_manifest_sha256']==finalize_hash and r['evidence_manifest_sha256']==evidence_hash]
