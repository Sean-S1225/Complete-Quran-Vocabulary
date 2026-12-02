"""One isolated legacy 04 replay from ordinary functions; compare retained audit outputs."""
import argparse,json
from pathlib import Path
import pandas as pd
from quran_vocab.finalize.legacy import finalize_legacy
from quran_vocab.artifacts import stage_output
from quran_vocab.pipeline import digest


def run(root,output):
    protected=[root/name for name in ['manual_lexeme_review.csv','vocabulary_frozen.pkl','vocabulary_occurrences_frozen.pkl']]
    before={str(path):digest(path) for path in protected}
    work,final,occ,context=finalize_legacy(
        pd.read_pickle(root/'vocabulary_frozen.pkl'),pd.read_pickle(root/'vocabulary_occurrences_frozen.pkl'),
        pd.read_csv(root/'manual_lexeme_review.csv',keep_default_na=False,encoding='utf-8-sig'),
        pd.read_csv(root/'quran-morph.csv',keep_default_na=False),
        pd.read_csv(root/'QF_Database.csv',keep_default_na=False),root/'quran-uthmani.txt')
    report={}
    for label,frame,file in [('final',final,'final_lexicon.pkl'),('context',context,'waqf_context_map.pkl')]:
        reference=pd.read_pickle(root/'audit_evidence/run04'/file)
        if list(reference.columns)!=list(frame.columns) or not reference.index.equals(frame.index):
            raise ValueError(f'{label} schema/index mismatch {list(frame.columns)} vs {list(reference.columns)}')
        changes={column:sum(repr(a)!=repr(b) for a,b in zip(reference[column],frame[column])) for column in frame}
        report[label]={'shape':list(frame.shape),'differences':{key:value for key,value in changes.items() if value}}
        if any(changes.values()):raise ValueError(json.dumps(report))
    if any(digest(Path(path))!=value for path,value in before.items()):raise ValueError('Protected input changed')
    report['verdict']='PASS';report['input_hashes']=before
    with stage_output(output,protected) as directory:
        final.to_pickle(directory/'legacy_final.pkl')
        (directory/'parity.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args();run(args.root.resolve(),args.output.resolve())
