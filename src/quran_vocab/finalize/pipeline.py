"""Manifest-checked finalization of a trusted locally generated evidence stage."""
import json
import hashlib
from pathlib import Path
from importlib.metadata import version
import pandas as pd
from ..artifacts import stage_output
from ..pipeline import digest
from ..corpus.build import read_qf
from ..lexicon.selection import retrieve_citations,POLICY_VERSION
from .corrected import finalize_corrected


def load_acceptance_ledger(path):
    """Reject duplicate JSON keys instead of silently replacing adjudications."""
    def unique_object(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError(f'Duplicate acceptance-ledger key: {key}')
            result[key]=value
        return result
    content=Path(path).read_bytes()
    ledger=json.loads(content.decode('utf-8-sig'),object_pairs_hook=unique_object)
    if not isinstance(ledger,dict) or ledger.get('policy_version')!=POLICY_VERSION:
        raise ValueError('Acceptance ledger policy mismatch')
    decisions=ledger.get('decisions',{})
    if not isinstance(decisions,dict) or any(not isinstance(value,dict) for value in decisions.values()):
        raise ValueError('Acceptance decisions must be evidence-bound objects')
    return decisions,hashlib.sha256(content).hexdigest()


def run_finalize(input_dir,evidence_dir,output_dir,*,acceptance_path=None,review_path=None):
    root,evidence,output=map(lambda path:Path(path).resolve(),[input_dir,evidence_dir,output_dir])
    manifest_path=evidence/'manifest.json'
    manifest=json.loads(manifest_path.read_text())
    if manifest.get('profile')!='corrected-v1' or not manifest.get('evidence'):
        raise ValueError('Corrected complete evidence manifest required')
    if not (evidence/'complete.json').is_file():raise ValueError('Incomplete evidence stage')
    required=['vocabulary_frozen.pkl','vocabulary_occurrences_frozen.pkl','validated_quranmorph.csv']
    for name in required:
        if name not in manifest['output_hashes'] or digest(evidence/name)!=manifest['output_hashes'][name]:
            raise ValueError(f'Upstream artifact mismatch: {name}')
    sources=[root/name for name in ['manual_lexeme_review.csv','QF_Database.csv','quran-uthmani.txt','kaikki.org-dictionary-Arabic.jsonl']]
    hashes={p.name:digest(p) for p in sources}
    for name in ['QF_Database.csv','quran-uthmani.txt','kaikki.org-dictionary-Arabic.jsonl']:
        if hashes[name]!=manifest['source_hashes'][name]:raise ValueError(f'Upstream source mismatch: {name}')
    code_root=Path(__file__).parents[1]
    code={str(p.relative_to(code_root)):digest(p) for p in code_root.rglob('*.py')}
    accepted={}
    protected=sources+list(evidence.iterdir())
    if acceptance_path is not None:
        acceptance_path=Path(acceptance_path).resolve();protected.append(acceptance_path)
        accepted,hashes['acceptance_ledger']=load_acceptance_ledger(acceptance_path)
    review_store=None
    if review_path is not None:
        from ..review.decisions import load_store
        review_path=Path(review_path).resolve();protected.append(review_path)
        review_store,hashes['field_review_store']=load_store(review_path)
    # Hash-verified local pickle is intentional trusted-code input, not an arbitrary interchange format.
    vocabulary=pd.read_pickle(evidence/'vocabulary_frozen.pkl')
    occurrences=pd.read_pickle(evidence/'vocabulary_occurrences_frozen.pkl')
    manual=pd.read_csv(root/'manual_lexeme_review.csv',keep_default_na=False,encoding='utf-8-sig')
    qm=pd.read_csv(evidence/'validated_quranmorph.csv',keep_default_na=False)
    qf=read_qf(root/'QF_Database.csv')
    snapshot=hashes['kaikki.org-dictionary-Arabic.jsonl']
    with stage_output(output,protected) as directory:
        index=retrieve_citations(vocabulary,root/'kaikki.org-dictionary-Arabic.jsonl',snapshot)
        work,final,enriched,context=finalize_corrected(vocabulary,occurrences,manual,qm,qf,root/'quran-uthmani.txt',
                                      citation_index=index,snapshot_hash=snapshot,accepted_records=accepted,review_store=review_store)
        final.to_pickle(directory/'review_candidates.pkl')
        context.to_pickle(directory/'context_map.pkl')
        # Human-readable scalars only; nested evidence remains in the hash-tracked pickle.
        scalar=[column for column in final if not any(isinstance(value,(dict,list,tuple,set)) for value in final[column])]
        final[scalar].reset_index().to_csv(directory/'review_candidates.csv',index=False,encoding='utf-8-sig')
        summary={'schema_version':1,'profile':'review-candidates-v1','policy_version':POLICY_VERSION,
            'source_hashes':{**manifest['source_hashes'],**hashes},'upstream_manifest_sha256':digest(manifest_path),'code_hashes':code,
            'packages':{name:version(name) for name in ['pandas','numpy']},
            'lexemes':len(final),'contexts':len(context),'included_segments':len(enriched),
            'accepted_entry_count':int(final['Accepted Entry ID'].ne('').sum()),
            'legacy_preview_count':int(final['Legacy Reviewed'].sum()),
            'quarantined_rows':int(final['Manual Quarantine'].map(bool).sum()),
            'nonempty_definition_previews':int(final.Definition.ne('').sum()),
            'requires_review_count':int(final['Auto QA Flag'].sum()),'release_ready':False,
            'audio_availability_checked':False,'context_semantics_certified':False}
        if any(digest(path)!=hashes[path.name] for path in sources):raise ValueError('Source changed during finalize')
        if review_path is not None and digest(review_path)!=hashes['field_review_store']:raise ValueError('Review store changed during finalize')
        if acceptance_path is not None and digest(acceptance_path)!=hashes['acceptance_ledger']:raise ValueError('Acceptance ledger changed')
        if {str(p.relative_to(code_root)):digest(p) for p in code_root.rglob('*.py')}!=code:raise ValueError('Implementation changed during finalize')
        summary['output_hashes']={path.name:digest(path) for path in directory.iterdir() if path.is_file()}
        (directory/'manifest.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
    return summary
