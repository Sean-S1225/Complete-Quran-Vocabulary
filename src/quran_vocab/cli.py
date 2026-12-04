"""Explicit offline workflow; acquisition and public/trusted release remain gated."""
import argparse
import json
from pathlib import Path
from .contracts import SCHEMA_VERSION, STAGES


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    commands.add_parser('stages')
    report=commands.add_parser('report').add_subparsers(dest='report',required=True)
    frequency=report.add_parser('frequency')
    frequency.add_argument('--occurrences',type=Path,required=True)
    frequency.add_argument('--output-dir',type=Path,required=True)
    finalize=commands.add_parser('finalize',help='Offline unresolved review candidates; no audio/package build')
    finalize.add_argument('--input-dir',type=Path,required=True)
    finalize.add_argument('--evidence-dir',type=Path,required=True)
    finalize.add_argument('--output-dir',type=Path,required=True)
    finalize.add_argument('--acceptances',type=Path,help='Optional evidence-bound adjudication ledger; never inferred from legacy Reviewed')
    finalize.add_argument('--reviews',type=Path,help='Explicit v2 field-review store; never writes decisions')
    review=commands.add_parser('review').add_subparsers(dest='review_command',required=True)
    prepare=review.add_parser('prepare')
    for name in ['finalized-dir','evidence-dir','legacy-csv','output-dir']:prepare.add_argument('--'+name,type=Path,required=True)
    prepare.add_argument('--previous-store',type=Path)
    record=review.add_parser('record')
    for name in ['store','finalized-dir','proposal']:record.add_argument('--'+name,type=Path,required=True)
    record.add_argument('--expected-revision',required=True)
    media=commands.add_parser('media',help='Offline cache realization; unlistened audio omitted')
    for name in ['input-dir','evidence-dir','finalized-dir','output-dir','cache-dir']:
        media.add_argument('--'+name,type=Path,required=True)
    media.add_argument('--listening-ledger',type=Path)
    media.add_argument('--audio-required',action='store_true')
    package=commands.add_parser('package',help='Explicit experimental review package')
    for name in ['finalized-dir','media-dir','output-dir']:package.add_argument('--'+name,type=Path,required=True)
    package.add_argument('--experimental',action='store_true')
    package.add_argument('--subset',type=int)
    package.add_argument('--input-dir',type=Path,help='Explicit source root for exact source-local notices')
    readiness_command=commands.add_parser('readiness',help='Report blocked gates; never publishes or certifies content')
    for name in ['finalized-dir','media-dir','package-dir','output-dir']:readiness_command.add_argument('--'+name,type=Path,required=True)
    readiness_command.add_argument('--rights-ledger',type=Path)
    readiness_command.add_argument('--import-evidence',type=Path)
    validate=commands.add_parser('validate')
    validate.add_argument('--stage-dir',type=Path,required=True)
    build_command=commands.add_parser('build',help='Offline experimental pipeline; no decision writes/network')
    for name in ['input-dir','output-dir','cache-dir']:build_command.add_argument('--'+name,type=Path,required=True)
    build_command.add_argument('--evidence-dir',type=Path)
    build_command.add_argument('--finalized-dir',type=Path)
    build_command.add_argument('--listening-ledger',type=Path)
    build_command.add_argument('--reviews',type=Path)
    build_command.add_argument('--resume',action='store_true')
    build_command.add_argument('--experimental',action='store_true',required=True)
    snapshot=commands.add_parser('snapshot-collection',help='Read-only explicit collection snapshot; close Anki first')
    snapshot.add_argument('--collection',type=Path,required=True);snapshot.add_argument('--output-dir',type=Path,required=True)
    update=commands.add_parser('plan-update',help='Three-way fields/tags plan, never applies collection changes')
    for name in ['previous-manifest','incoming-manifest','snapshot','output-dir']:update.add_argument('--'+name,type=Path,required=True)
    for name in ['corpus','evidence']:
        stage=commands.add_parser(name)
        stage.add_argument('--input-dir',type=Path,required=True)
        stage.add_argument('--output-dir',type=Path,required=True)
        stage.add_argument('--profile',choices=['legacy-parity','corrected-v1'],default='corrected-v1')
        stage.add_argument('--csv-exports',action='store_true',help='Optional large nested CSV exports; pickles remain authoritative')
        stage.add_argument('--without-camel',action='store_true',help='Explicit diagnostic mode; not full frozen parity')
    args=parser.parse_args(argv)
    if args.command=='stages':
        print(json.dumps({'schema_version':SCHEMA_VERSION,'stages':{name:vars(stage) for name,stage in STAGES.items()}},indent=2))
    elif args.command=='review':
        from .review.pipeline import prepare,record
        if args.review_command=='prepare':
            result=prepare(args.finalized_dir,args.evidence_dir,args.legacy_csv,args.output_dir,args.previous_store)
        else:result=record(args.store,args.finalized_dir,args.proposal,args.expected_revision)
        print(json.dumps(result,indent=2))
    elif args.command in {'snapshot-collection','plan-update'}:
        from .anki.updates import snapshot_collection,plan_update
        from .artifacts import stage_output
        from .manifests import write_json
        from .pipeline import digest
        if args.command=='snapshot-collection':
            value=snapshot_collection(args.collection);protected=[args.collection];name='snapshot.json'
        else:
            value=plan_update(json.loads(args.previous_manifest.read_text()),json.loads(args.incoming_manifest.read_text()),json.loads(args.snapshot.read_text()))
            protected=[args.previous_manifest,args.incoming_manifest,args.snapshot];name='update-plan.json'
        with stage_output(args.output_dir,protected) as work:
            write_json(work/name,value);write_json(work/'manifest.json',{'profile':args.command,'output_hashes':{name:digest(work/name)},'apply_supported':False})
        print(json.dumps({'status':'plan/snapshot saved; no collection mutation','output':str(args.output_dir)}))
    elif args.command=='readiness':
        from .distribution import readiness
        print(json.dumps(readiness(args.finalized_dir,args.media_dir,args.package_dir,args.output_dir,rights_path=args.rights_ledger,import_evidence=args.import_evidence),indent=2))
    elif args.command=='media':
        from .media.pipeline import run_media
        print(json.dumps(run_media(args.input_dir,args.evidence_dir,args.finalized_dir,args.output_dir,args.cache_dir,
            listening_ledger=args.listening_ledger,audio_required=args.audio_required),indent=2))
    elif args.command=='package':
        from .anki.package import run_package
        print(json.dumps(run_package(args.finalized_dir,args.media_dir,args.output_dir,experimental=args.experimental,subset=args.subset,source_root=args.input_dir),indent=2))
    elif args.command=='validate':
        from .manifests import load_stage
        manifest,fingerprint=load_stage(args.stage_dir)
        if manifest.get('profile')=='package-v1':
            from .anki.package import verify_package
            verify_package(args.stage_dir/'review-candidate.apkg',manifest)
        print(json.dumps({'status':'PASS hash/structural checks','profile':manifest.get('profile'),'manifest_sha256':fingerprint,'release_ready':False}))
    elif args.command=='build':
        from .workflow import build
        print(json.dumps(build(args.input_dir,args.output_dir,args.cache_dir,evidence=args.evidence_dir,finalized=args.finalized_dir,
            listening=args.listening_ledger,reviews=args.reviews,resume=args.resume),indent=2))
    elif args.command=='finalize':
        from .finalize.pipeline import run_finalize
        print(json.dumps(run_finalize(args.input_dir,args.evidence_dir,args.output_dir,acceptance_path=args.acceptances,review_path=args.reviews),indent=2))
    elif args.command=='report':
        import pandas as pd
        from .artifacts import stage_output
        from .reports.frequency import frequency_report
        with stage_output(args.output_dir,[args.occurrences]) as work:
            frequency_report(pd.read_csv(args.occurrences,keep_default_na=False)).to_csv(work/'frequency.csv',index=False)
    else:
        from .pipeline import run_cached
        report=run_cached(args.input_dir,args.output_dir,corrected=args.profile=='corrected-v1',
                          evidence=args.command=='evidence',include_camel=not args.without_camel,csv_exports=args.csv_exports)
        print(json.dumps(report,indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())
