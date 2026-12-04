"""Isolated review queues and explicitly versioned human proposals."""
from pathlib import Path
import pandas as pd
from .decisions import (FIELDS, new_store, load_store, save_store, record_proposal,
                        fingerprint, decision_state, strict_json)
from .store import load as load_legacy
from ..artifacts import stage_output
from ..manifests import load_stage, write_json, runtime_stamp
from ..pipeline import digest


def prepare(finalized, evidence, legacy, output, previous=None):
    finalized,evidence,legacy,output=map(lambda p:Path(p).resolve(),[finalized,evidence,legacy,output])
    fm,fh=load_stage(finalized,'review-candidates-v1',required=['review_candidates.pkl'])
    em,eh=load_stage(evidence,'corrected-v1',required=['identity_occurrences.csv'])
    if fm['upstream_manifest_sha256']!=eh: raise ValueError('Review stage parent mismatch')
    rows,legacy_hash=load_legacy(legacy)
    if fm['source_hashes']['manual_lexeme_review.csv']!=legacy_hash: raise ValueError('Legacy CSV changed since candidate build')
    final=pd.read_pickle(finalized/'review_candidates.pkl')
    if not final.index.is_unique: raise ValueError('Duplicate candidate identity')
    # Derive the corrected summary from hash-bound coordinate mapping, not the
    # historical provisional summary or an unhashed diagnostic CSV.
    from ..pipeline import summarize_identity
    migration=summarize_identity(pd.read_csv(evidence/'identity_occurrences.csv',keep_default_na=False)).to_dict('records')
    store=new_store(rows,migration,final.index)
    if previous:
        old,previous_hash=load_store(previous)
        if old['legacy_archive']!=store['legacy_archive'] or old['identity_map']!=store['identity_map'] or set(old['records'])!=set(store['records']):
            raise ValueError('New identities/legacy inputs require explicit migration; previous store preserved')
        store=old
    else: previous_hash=None
    queue=[];states={field:{} for field in FIELDS}
    reviewed_legacy_ids={r['Vocabulary ID'] for r in rows if str(r.get('Reviewed','')).lower() in {'true','1','yes','y'}}
    for key,row in final.sort_values('Frequency Rank').iterrows():
        origins=[old for old, relation in store['identity_map'].items() if key in relation['targets'] and old in store['legacy_archive']]
        state={field:decision_state(store,key,row,field) for field in FIELDS}
        for field,status in state.items(): states[field][status]=states[field].get(status,0)+1
        quarantine=row.get('Manual Quarantine',{})
        queue.append({'vocabulary_id':key,'frequency_rank':int(row['Frequency Rank']),
            'priority':0 if quarantine else (1 if any(old in reviewed_legacy_ids for old in origins) else 2),
            'legacy_ids':origins,'legacy_confirmation_required':any(old in reviewed_legacy_ids for old in origins),
            'identity_confirmation_required':any(store['identity_map'][old]['requires_identity_review'] for old in store['identity_map'] if key in store['identity_map'][old]['targets']),
            'values':{field:row[FIELDS[field][0]] for field in FIELDS},'field_states':state,
            'fingerprints':{field:{mode:fingerprint(key,row,field,mode) for mode in ['inherit','replace','suppress']} for field in FIELDS},
            'quarantine':quarantine,'review_reasons':row.get('Review Reasons',[]),
            'morphology':row.get('Morphology Signature',{}),
            'dictionary_candidates':row.get('Dictionary Candidate Evidence',[]),
            'occurrence_evidence':row.get('Raw Word Gloss Evidence',[]),
            'full_card_approval':False})
    by_id={record['vocabulary_id']:record for record in queue}
    legacy_confirmation=[]
    for key in sorted(reviewed_legacy_ids):
        relation=store['identity_map'][key]
        # Only an unchanged one-to-one identity with all three new field
        # adjudications can confirm an old review. Merge/split cases stay pending.
        confirmed=(not relation['requires_identity_review'] and relation['targets']==[key]
            and all(state=='accepted' for state in by_id[key]['field_states'].values()))
        legacy_confirmation.append({'legacy_id':key,'targets':relation['targets'],
            'disposition':relation['disposition'],
            'status':'confirmed_by_current_field_reviews' if confirmed else 'human_confirmation_pending',
            'record':store['legacy_archive'][key]})
    summary={'schema_version':1,'scope':'lexical evidence collection only','legacy_rows_preserved':len(rows),
        'legacy_reviewed_preserved':len(reviewed_legacy_ids),'legacy_confirmed':sum(r['status']=='confirmed_by_current_field_reviews' for r in legacy_confirmation),
        'legacy_pending_rows':len(rows)-len(reviewed_legacy_ids),'current_candidates':len(final),
        'field_states':states,'quarantined_candidates':sum(bool(r['quarantine']) for r in queue),
        'legacy_retired':sum(not store['identity_map'][key]['targets'] for key in store['legacy_archive']),
        'full_card_review_resume_allowed':False,'public_release_allowed':False,
        'blockers':['human_legacy_confirmation','expert_semantic_gold','audio_mapping_listening_gold',
                    'source_acquisition_storage_viability','mobile_accessibility_acceptance']}
    protected=[*finalized.iterdir(),*evidence.iterdir(),legacy]+([Path(previous)] if previous else [])
    with stage_output(output,protected) as work:
        write_json(work/'review-store.json',store);(work/'review-store.json').chmod(0o600)
        write_json(work/'queue.json',{'scope':summary['scope'],'records':sorted(queue,key=lambda r:(r['priority'],r['frequency_rank'],r['vocabulary_id']))})
        write_json(work/'legacy-confirmation.json',legacy_confirmation);write_json(work/'verification.json',summary)
        if load_stage(finalized)[1]!=fh or load_stage(evidence)[1]!=eh or digest(legacy)!=legacy_hash: raise ValueError('Review sources changed')
        if previous and load_store(previous)[1]!=previous_hash: raise ValueError('Previous store changed')
        write_json(work/'manifest.json',{'profile':'review-queue-v2','runtime':runtime_stamp(),
            'finalize_manifest_sha256':fh,'evidence_manifest_sha256':eh,'legacy_sha256':legacy_hash,
            'previous_store_sha256':previous_hash,'release_ready':False,
            'output_hashes':{p.name:digest(p) for p in work.iterdir() if p.is_file()}})
    return summary


def record(store_path, finalized, proposal_path, expected_revision):
    """Updates only a WORKING COPY store, never a build artifact or legacy CSV."""
    path=Path(store_path).resolve()
    # Keep immutable queue artifacts valid. Copy its store to a dedicated working directory.
    if (path.parent/'manifest.json').exists(): raise ValueError('Copy store outside immutable artifact stage before editing')
    fm,fh=load_stage(finalized,'review-candidates-v1',required=['review_candidates.pkl'])
    final=pd.read_pickle(Path(finalized)/'review_candidates.pkl')
    store,revision=load_store(path)
    if revision!=expected_revision: raise ValueError('Stale review revision')
    proposal=strict_json(proposal_path)
    if proposal.get('finalize_manifest_sha256')!=fh: raise ValueError('Proposal references different candidate stage')
    updated=record_proposal(store,final,proposal)
    if load_stage(finalized)[1]!=fh: raise ValueError('Candidate stage changed')
    return {'revision':save_store(path,updated,expected_revision),'full_card_approval':False}
