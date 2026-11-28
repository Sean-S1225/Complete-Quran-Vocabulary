"""Compare extracted legacy tables to retained audit inputs; trusted local pickles only."""
import argparse
import json
from pathlib import Path
import pandas as pd


def compare(root, result):
    report={}
    for name in ['vocabulary_frozen.pkl','vocabulary_occurrences_frozen.pkl']:
        old,new=pd.read_pickle(root/name),pd.read_pickle(result/name)
        if list(old.columns)!=list(new.columns) or not old.index.equals(new.index):
            raise ValueError(f'{name}: schema/index mismatch')
        changes={column:sum(repr(a)!=repr(b) for a,b in zip(old[column],new[column])) for column in old}
        report[name]={'shape':list(new.shape),'changes':{k:v for k,v in changes.items() if v}}
        if any(changes.values()):raise ValueError(json.dumps(report))
    old=pd.read_csv(root/'QuranTotalMergedDatabase.csv')
    new=pd.read_csv(result/'QuranTotalMergedDatabase.csv')
    if not old.equals(new):raise ValueError('01 merged corpus parity failed')
    report['merged_corpus']='exact dataframe equality'
    report['verdict']='PASS'
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path);parser.add_argument('result',type=Path)
    args=parser.parse_args()
    report=compare(args.root,args.result)
    (args.result/'parity-verification.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
