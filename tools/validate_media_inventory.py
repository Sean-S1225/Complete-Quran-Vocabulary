"""Read-only validation of existing local MP3s; never certifies spoken identity or adopts URL mappings."""
import argparse,json
from pathlib import Path
from quran_vocab.media.validated import validate_audio,AudioValidationError
from quran_vocab.artifacts import stage_output
from quran_vocab.manifests import write_json,runtime_stamp
from quran_vocab.pipeline import digest


def run(source,output):
    source,output=source.resolve(),output.resolve();report=[]
    for path in sorted(source.glob('*.mp3')):
        before=digest(path)
        try:record={'file':path.name,'status':'decoded',**validate_audio(path),'audible_identity':'UNVERIFIED'}
        except AudioValidationError as exc:record={'file':path.name,'status':'invalid','reason':str(exc),'sha256':before}
        if digest(path)!=before:raise ValueError('Existing media changed')
        report.append(record)
    with stage_output(output,[source]) as directory:
        write_json(directory/'inventory.json',report)
        summary={'schema_version':1,'profile':'media-inventory-v1','runtime':runtime_stamp(),'files':len(report),
                 'valid':sum(r['status']=='decoded' for r in report),'audible_identity':'UNVERIFIED',
                 'source_modified':False,'output_hashes':{'inventory.json':digest(directory/'inventory.json')}}
        write_json(directory/'manifest.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='runtime'},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);args=p.parse_args();run(args.source,args.output)
