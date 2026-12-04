"""Offline CLI orchestration with resumable, version-bound stage references."""
import json,os
from pathlib import Path
from .artifacts import stage_output
from .manifests import load_stage,write_json,runtime_stamp
from .pipeline import digest,run_cached
from .finalize.pipeline import run_finalize
from .media.pipeline import run_media
from .anki.package import run_package


def build(root,output,cache_dir,*,evidence=None,finalized=None,listening=None,reviews=None,resume=False):
    root,output,cache_dir=map(lambda p:Path(p).resolve(),[root,output,cache_dir])
    for source in [evidence,finalized]:
        if source is not None:
            source=Path(source).resolve()
            if output==source or source in output.parents or output in source.parents:raise ValueError('Build output overlaps reused input stage')
    if finalized and not evidence:raise ValueError('Reusing finalized data also requires its explicit evidence parent')
    config={'root':str(root),'cache_dir':str(cache_dir),'evidence':str(Path(evidence).resolve()) if evidence else None,
            'finalized':str(Path(finalized).resolve()) if finalized else None,'listening':str(Path(listening).resolve()) if listening else None,
            'runtime':runtime_stamp(),'source_hashes':{name:digest(root/name) for name in ['quranic-corpus-morphology-0.4.txt','QF_Database.csv','quran-morph.csv',
                'kaikki.org-dictionary-Arabic.jsonl','quran-uthmani.txt','manual_lexeme_review.csv']}}
    config['reviews']=str(Path(reviews).resolve()) if reviews else None
    if reviews:config['review_store_hash']=digest(reviews)
    if listening:config['listening_hash']=digest(listening)
    if reviews and finalized:raise ValueError('Reviewed build must recompute finalization; do not reuse finalized input')
    if output.exists() and not resume:raise FileExistsError('Existing build requires explicit --resume')
    if not output.exists():output.mkdir(parents=True)
    lock=output/'.build.lock'
    descriptor=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(descriptor)
    try:
        state_path=output/'state.json'
        if state_path.exists():
            state=json.loads(state_path.read_text())
            if state['config']!=config:raise ValueError('Resume source/config/runtime changed; use a new build directory')
        else:state={'schema_version':1,'config':config,'stages':{}}
        def save():
            temporary=output/'.state.tmp';write_json(temporary,state);os.replace(temporary,state_path)
        def execute(name,path,profile,action):
            path=Path(path).resolve()
            if name in state['stages']:
                _,fingerprint=load_stage(path,profile)
                if fingerprint!=state['stages'][name]['manifest_sha256']:raise ValueError('Recorded completed stage changed')
            else:
                if not (path/'complete.json').is_file():action()
                _,fingerprint=load_stage(path,profile)
                state['stages'][name]={'path':str(path),'manifest_sha256':fingerprint};save()
            return path
        save()
        ep=Path(evidence).resolve() if evidence else output/'evidence/result'
        ep=execute('evidence',ep,'corrected-v1',lambda:run_cached(root,output/'evidence',corrected=True))
        fp=Path(finalized).resolve() if finalized else output/'finalized/result'
        fp=execute('finalized',fp,'review-candidates-v1',lambda:run_finalize(root,ep,output/'finalized',review_path=reviews))
        mp=execute('media',output/'media/result','realized-v1',lambda:run_media(root,ep,fp,output/'media',cache_dir,listening_ledger=listening))
        pp=execute('package',output/'package/result','package-v1',lambda:run_package(fp,mp,output/'package',experimental=True,source_root=root))
        # Validate dependency links even on a resumed/reused stage.
        fm,fh=load_stage(fp);em,eh=load_stage(ep);mm,mh=load_stage(mp);pm,ph=load_stage(pp)
        if fm['upstream_manifest_sha256']!=eh or mm['finalize_manifest_sha256']!=fh or pm['media_manifest_sha256']!=mh:raise ValueError('Build chain mismatch')
        for manifest in [em,fm]:
            for name,fingerprint in manifest.get('source_hashes',{}).items():
                if name in config['source_hashes'] and config['source_hashes'][name]!=fingerprint:raise ValueError('Reused stage is stale against current sources/reviews')
        if runtime_stamp()!=config['runtime'] or any(digest(root/name)!=value for name,value in config['source_hashes'].items()):raise ValueError('Build source/runtime changed')
        if reviews and digest(reviews)!=config['review_store_hash']:raise ValueError('Review store changed during build')
        state['status']='complete-experimental';save()
        write_json(output/'complete.json',{'status':'complete-experimental','release_ready':False})
        return {'status':state['status'],'package':str(pp/'review-candidate.apkg'),'notes':pm['notes'],'release_ready':False}
    finally:lock.unlink(missing_ok=True)
