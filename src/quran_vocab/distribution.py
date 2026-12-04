"""Notice inventory and fail-closed readiness, not an inferred permission grant."""
import html
from pathlib import Path
from .manifests import load_stage, write_json, runtime_stamp
from .pipeline import digest
from .artifacts import stage_output
from .review.decisions import strict_json

# Retained primary-source research: AUDIT_REPORT.md section9; not fresh permissions.
SOURCES = {
    'qac': ('quranic-corpus-morphology-0.4.txt','https://corpus.quran.com/download/', 'identity, morphology, frequency'),
    'tanzil': ('quran-uthmani.txt','https://tanzil.net/docs/text_license', 'Arabic context and annotations'),
    'quran_foundation': ('QF_Database.csv','https://api-docs.quran.com/legal/developer-terms/', 'word glosses, coordinates, metadata'),
    'quranmorph': ('quran-morph.csv','https://sina.birzeit.edu/quran/', 'lexical and orthographic evidence'),
    'wiktionary_kaikki': ('kaikki.org-dictionary-Arabic.jsonl','https://en.wiktionary.org/wiki/Wiktionary:Copyrights', 'candidate evidence and dictionary adaptations'),
}


def source_notices(source_root, source_hashes):
    """Copy source-local comment notices verbatim; never include verse/data rows."""
    root=Path(source_root).resolve() if source_root else None
    records=[]
    for key,(name,url,usage) in SOURCES.items():
        record={'source':key,'input_name':name,'sha256':source_hashes.get(name),'url':url,'usage':usage,
                'clearance':'UNVERIFIED','notice':None}
        if root:
            path=root/name
            if not record['sha256']:raise ValueError('Source snapshot hash required for local notice')
            if digest(path)!=record['sha256']: raise ValueError('Notice source differs from finalized snapshot')
            if key in {'qac','tanzil'}:
                # Preserve exact bytes/newlines of comment blocks, including embedded notices.
                lines=path.read_bytes().splitlines(keepends=True)
                record['notice']=b''.join(line for line in lines if line.startswith(b'#')).decode('utf-8-sig')
                if 'Copyright' not in record['notice']: raise ValueError('Expected local copyright notice absent')
        records.append(record)
    records += [{'source':'audio','sha256':None,'url':'https://quran.com/terms-and-conditions',
                 'usage':'recording-specific; none bundled unless listened and validated','clearance':'UNVERIFIED','notice':None},
                {'source':'camel_calima','sha256':None,'url':'https://camel-tools.readthedocs.io/en/latest/reference/packages.html',
                 'usage':'upstream diagnostic evidence; output/database scope unresolved','clearance':'UNVERIFIED','notice':None}]
    parts=['<h2>Source inventory — permissions unresolved</h2>',
           '<p>Experimental review candidate. Notices and links do not establish acquisition, storage, modification or redistribution permission. See repository source-viability findings. Dictionary entry/page attribution and recording-specific grants remain incomplete.</p>']
    for record in records:
        parts.append('<h3>'+html.escape(record['source'])+'</h3><p>'+html.escape(record['usage'])+' · <a href="'+html.escape(record['url'],quote=True)+'">Source / terms</a></p>')
        if record['notice']:parts.append('<pre>'+html.escape(record['notice'])+'</pre>')
    return {'research_basis':'AUDIT_REPORT.md §9 (2026-11-06); historical grants remain unresolved',
            'cleared_for_distribution':False,'sources':records},'\n'.join(parts)


def check_rights(ledger, hashes, *,audio_hashes=()):
    """Require explicit attributed per-snapshot scopes. No empty booleans suffice."""
    scopes=['acquisition','storage','modification','redistribution']
    required={key:hashes.get(name) for key,(name,_,_) in SOURCES.items()}
    if audio_hashes: required['audio']=sorted(audio_hashes)
    result={}
    records=ledger.get('sources',{}) if isinstance(ledger,dict) else {}
    for key,fingerprint in required.items():
        record=records.get(key,{})
        refs=record.get('evidence_refs',[]) if isinstance(record,dict) else []
        supported=(isinstance(record,dict) and fingerprint is not None and record.get('snapshot_sha256')==fingerprint
            and isinstance(record.get('reviewer'),str) and bool(record['reviewer'].strip())
            and isinstance(record.get('license_or_grant'),str) and bool(record['license_or_grant'].strip())
            and isinstance(record.get('attribution_decision'),str) and bool(record['attribution_decision'].strip())
            and isinstance(refs,list) and bool(refs) and all(isinstance(r,str) and r.strip() for r in refs)
            and isinstance(record.get('scopes'),dict)
            and all(record['scopes'].get(scope)=='allowed' for scope in scopes))
        result[key]='recorded_scope_evidence' if supported else 'UNVERIFIED'
    # A record is attributed evidence for an authorized reviewer, not machine legal adjudication.
    return result


def readiness(finalized,media,package,output,*,rights_path=None,import_evidence=None):
    import json
    import pandas as pd
    from .anki.package import verify_package
    finalized,media,package,output=map(lambda p:Path(p).resolve(),[finalized,media,package,output])
    fm,fh=load_stage(finalized,'review-candidates-v1',required=['review_candidates.pkl'])
    mm,mh=load_stage(media,'realized-v1',required=['realized.json'])
    pm,ph=load_stage(package,'package-v1',required=['review-candidate.apkg'])
    if mm['finalize_manifest_sha256']!=fh or pm['finalize_manifest_sha256']!=fh or pm['media_manifest_sha256']!=mh:
        raise ValueError('Readiness stage chain mismatch')
    verify_package(package/'review-candidate.apkg',pm)
    final=pd.read_pickle(finalized/'review_candidates.pkl')
    notes=json.loads((media/'realized.json').read_text())['notes']
    if set(final.index)!=set(notes):raise ValueError('Realized identities do not match finalization')
    accepted={field:sum(row.get(field) in {'accepted','accepted_absent'} for row in final['Lexical Field Status'])
              for field in ['headword','definition','plural']}
    rights=strict_json(rights_path) if rights_path else {}
    rights_status=check_rights(rights,fm['source_hashes'],audio_hashes=pm.get('media_hashes',{}).values())
    reimport='UNVERIFIED'
    if import_evidence:
        evidence=strict_json(import_evidence)
        if evidence.get('package_manifest_sha256')!=ph:raise ValueError('Import acceptance references different package')
        if evidence.get('verdict')=='PASS' and evidence.get('notes')==pm['notes'] and evidence.get('repeat_imports',0)>=2:
            reimport='PASS recorded disposable backend evidence'
    report={'schema_version':1,'profile':'readiness-v1','notes':pm['notes'],'population':len(final),
        'experimental':True,'release_ready':False,'personal_trusted_study_ready':False,
        'lexical_accepted_fields':accepted,'legacy_reviewed_rows':fm.get('legacy_preview_count'),
        'listened_audio_notes':sum(r['audio_status']=='listened_match' for r in notes.values()),
        'gates':{'artifact_integrity':'PASS','package_reimport':reimport,'lexical_semantics':'UNVERIFIED' if any(v<len(final) for v in accepted.values()) else 'field assertions recorded; expert gold still required',
                 'context_semantics':'UNVERIFIED','human_listening_gold':'UNVERIFIED','mobile_accessibility':'UNVERIFIED',
                 'rights':rights_status,'public_release_path':'disabled'},
        'blockers':['expert lexical/legacy confirmation','context and gold listening acceptance',
                    'source grants, attribution and compatibility adjudication','actual mobile/accessibility acceptance',
                    'public release remains disabled; no release is implied by this report'],
        'finalize_manifest_sha256':fh,'media_manifest_sha256':mh,'package_manifest_sha256':ph,
        'rights_ledger_sha256':digest(rights_path) if rights_path else None,
        'import_evidence_sha256':digest(import_evidence) if import_evidence else None}
    protected=[*finalized.iterdir(),*media.iterdir(),*package.iterdir()]+([Path(rights_path)] if rights_path else [])+([Path(import_evidence)] if import_evidence else [])
    with stage_output(output,protected) as work:
        write_json(work/'readiness.json',report)
        if load_stage(finalized)[1]!=fh or load_stage(media)[1]!=mh or load_stage(package)[1]!=ph:raise ValueError('Readiness inputs changed')
        for source,name in [(rights_path,'rights_ledger_sha256'),(import_evidence,'import_evidence_sha256')]:
            if source and digest(source)!=report[name]:raise ValueError('Acceptance evidence changed')
        write_json(work/'manifest.json',{'profile':'readiness-v1','runtime':runtime_stamp(),'release_ready':False,
            'output_hashes':{'readiness.json':digest(work/'readiness.json')}})
    return report
