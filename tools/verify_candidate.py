"""Verify corrected candidate deltas against preserved legacy tables, no production writes."""
import argparse
import json
from pathlib import Path
import pandas as pd


def verify(root,result):
    old=pd.read_pickle(root/'vocabulary_frozen.pkl')
    new=pd.read_pickle(result/'vocabulary_frozen.pkl')
    occurrences=pd.read_pickle(result/'vocabulary_occurrences_frozen.pkl')
    identity=pd.read_csv(result/'identity_occurrences.csv',keep_default_na=False)
    migration=pd.read_csv(result/'identity_migration.csv',keep_default_na=False)
    differences=pd.read_csv(result/'orthography_differences.csv',keep_default_na=False)
    frequency=pd.read_csv(result/'frequency.csv')
    if (len(occurrences),len(new)) != (75975,4843):raise ValueError('Unexpected corrected population')
    if new.Frequency.sum()!=len(occurrences):raise ValueError('Frequency sum mismatch')
    if identity.Disposition.eq('exclude-bound').sum()!=1910:raise ValueError('Wrong exclusion count')
    if identity.Disposition.eq('alias').sum()!=254:raise ValueError('Wrong alias occurrence count')
    counts=migration.Disposition.value_counts().to_dict()
    if counts.get('retired')!=26 or counts.get('alias')!=6:raise ValueError('Wrong ID migration counts')
    if differences['Extra Nun Anomaly'].sum()!=208:raise ValueError('Expected 208 auxiliary nun anomalies')
    if not occurrences.English.eq('None').sum()==5:raise ValueError('Five valid negative glosses not preserved')
    old_homographs={key for key in old.index if str(key)[-1:].isdigit()}
    if not old_homographs <= set(new.index):raise ValueError('Numerical QAC homograph lost')
    if list(frequency['Vocabulary ID']) != list(new.index):raise ValueError('Canonical rank order mismatch')
    from quran_vocab.pipeline import summarize_identity
    verified_migration=summarize_identity(identity)
    verified_migration.to_csv(result/'identity_migration_verified.csv',index=False)
    for key in ['PRON:>anaA','PRON:>antumo','PRON:humo','PRON:naHonu','PRON:humaA','PRON:hun~a']:
        record=verified_migration.set_index('Old Vocabulary ID').loc[key]
        if not record['Requires Identity Review']:raise ValueError(f'Changed survivor approval not invalidated: {key}')
    changes={}
    for column in old.columns:
        if column not in new:raise ValueError(f'Lost evidence column {column}')
        affected=[key for key in new.index if key in old.index and repr(old.at[key,column])!=repr(new.at[key,column])]
        if affected:changes[column]=affected
    counts=verified_migration.Disposition.value_counts().to_dict()
    from quran_vocab.pipeline import digest
    report={'verdict':'PASS candidate structural/delta checks; not linguistic deck certification',
            'included_segments':len(occurrences),'lexemes':len(new),'id_dispositions':counts,
            'restored_None_glosses':5,'auxiliary_nun_anomalies_quarantined':208,
            'field_change_counts':{k:len(v) for k,v in changes.items()},'field_changed_ids':changes,
            'authoritative_identity_review_table':'identity_migration_verified.csv',
            'identity_review_table_sha256':digest(result/'identity_migration_verified.csv'),
            'parent_build_manifest_sha256':digest(result/'manifest.json'),
            'verification_tool_sha256':digest(Path(__file__))}
    (result/'candidate-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='field_changed_ids'},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('result',type=Path)
    args=p.parse_args();verify(args.root,args.result)
