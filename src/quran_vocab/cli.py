"""Explicit cached workflow; acquisition, finalization and packaging remain later stages."""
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
    elif args.command=='finalize':
        from .finalize.pipeline import run_finalize
        print(json.dumps(run_finalize(args.input_dir,args.evidence_dir,args.output_dir,acceptance_path=args.acceptances),indent=2))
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
