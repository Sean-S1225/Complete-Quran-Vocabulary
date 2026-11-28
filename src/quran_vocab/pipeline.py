"""Cached corpus/evidence stage orchestration. Never writes production input paths."""
import hashlib
import io
import json
import platform
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import pandas as pd
from .artifacts import stage_output
from .corpus.build import build_corpus, read_qf, parse_qac
from .reports.frequency import frequency_report, validate_aggregation

INPUTS = ['quranic-corpus-morphology-0.4.txt','QF_Database.csv','quran-morph.csv',
          'kaikki.org-dictionary-Arabic.jsonl','quran-uthmani.txt']


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def csv_boundary(frame, legacy):
    # Deliberately retain the notebook's persisted CSV semantics, including object repr.
    return pd.read_csv(io.StringIO(frame.to_csv(index=False)), keep_default_na=legacy)


def run_cached(input_dir, output_dir, *, corrected=False, evidence=True, include_camel=True, csv_exports=False):
    root,output=Path(input_dir).resolve(),Path(output_dir).resolve()
    sources=[root/name for name in INPUTS if evidence or name != 'kaikki.org-dictionary-Arabic.jsonl']
    code_root=Path(__file__).parent
    code_at_start={str(p.relative_to(code_root)):digest(p) for p in code_root.rglob('*.py')}
    if any(not path.is_file() for path in sources):raise ValueError('Required local source snapshot absent')
    # Refuse all production source/data locations and any ancestor that could replace them.
    protected=sources+[root/'manual_lexeme_review.csv',root/'vocabulary_frozen.pkl',root/'vocabulary_occurrences_frozen.pkl']
    hashes={path.name:digest(path) for path in sources}
    if corrected and hashes[INPUTS[0]] != 'a1d12923815341face765083805d2148ed2d9f5cc3f7d6665219d887675d8c46':
        raise ValueError('Identity policy v1 requires the adjudicated QAC snapshot; review a new source before use')
    qf=read_qf(root/'QF_Database.csv',legacy_na=not corrected)
    qac,merged,identity=build_corpus(root/INPUTS[0],qf,corrected=corrected)
    quranmorph=pd.read_csv(root/'quran-morph.csv',keep_default_na=False)
    orthography=None
    residuals=[]
    if corrected:
        from .corpus.orthography import validated_orthography
        raw,_=parse_qac(root/INPUTS[0])
        quranmorph,orthography,residuals=validated_orthography(quranmorph,raw,qf,root/'quran-uthmani.txt')
    occurrences=csv_boundary(merged,legacy=not corrected)
    if corrected:
        occurrences=occurrences.sort_values(['Surah','Ayah','Word','Segment'],kind='stable').reset_index(drop=True)
        validate_aggregation(occurrences)
    with stage_output(output,protected) as work:
        qac.to_parquet(work/'qac_morphology.parquet',index=False)
        merged.to_csv(work/'QuranTotalMergedDatabase.csv',index=False)
        frequency_report(occurrences).to_csv(work/'frequency.csv',index=False)
        if identity is not None:
            identity.to_csv(work/'identity_occurrences.csv',index=False)
            summarize_identity(identity).to_csv(work/'identity_migration.csv',index=False)
        if orthography is not None:
            orthography.to_csv(work/'orthography_differences.csv',index=False)
            quranmorph.to_csv(work/'validated_quranmorph.csv',index=False)
        if evidence:
            from .lexicon.evidence import build_evidence
            frozen,enriched,queue=build_evidence(occurrences,qac,quranmorph,root/'kaikki.org-dictionary-Arabic.jsonl',qf,include_camel=include_camel)
            if corrected:
                ranks=frequency_report(occurrences).set_index('Vocabulary ID')['Frequency Rank']
                frozen['Frequency Rank']=ranks
                frozen=frozen.sort_values('Frequency Rank')
                validate_aggregation(enriched)
            frozen.to_pickle(work/'vocabulary_frozen.pkl')
            enriched.to_pickle(work/'vocabulary_occurrences_frozen.pkl')
            if csv_exports:
                write_nested_csv(frozen,work/'vocabulary_frozen.csv.gz',include_index=True)
                write_nested_csv(enriched,work/'vocabulary_occurrences_frozen.csv.gz')
            queue.to_csv(work/'manual_lexeme_review.proposed.csv',index=False,encoding='utf-8-sig')
        if any(digest(path)!=hashes[path.name] for path in sources):raise ValueError('Source changed during build')
        code={str(p.relative_to(Path(__file__).parent)):digest(p) for p in Path(__file__).parent.rglob('*.py')}
        if code != code_at_start:
            raise ValueError('Implementation changed during build; discard mixed-version candidate')
        packages={}
        for name in ['numpy','pandas','pyarrow','camel-tools']:
            try: packages[name]=version(name)
            except PackageNotFoundError: packages[name]=None
        manifest={'schema_version':1,'profile':'corrected-v1' if corrected else 'legacy-parity',
                  'source_hashes':hashes,'code_hashes':code,'python':platform.python_version(),
                  'pandas':pd.__version__,'packages':packages,'camel_resource':'calima-msa-r13' if include_camel and evidence else None,'include_camel':include_camel,'evidence':evidence,'csv_exports':csv_exports,
                  'included_segments':len(occurrences),'lexemes':occurrences['Vocabulary ID'].nunique(),
                  'selected_word_coordinates':len(occurrences[['Surah','Ayah','Word']].drop_duplicates()),
                  'known_qac_tanzil_residuals':residuals,
                  'output_hashes':{p.name:digest(p) for p in work.iterdir() if p.is_file()},
                  'release_ready':False}
        (work/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    return manifest


def summarize_identity(mapping):
    records=[]
    retained=mapping.loc[mapping['New Vocabulary ID'].ne('')]
    inbound=retained.groupby('New Vocabulary ID')['Old Vocabulary ID'].agg(lambda values:sorted(set(values))).to_dict()
    target_counts=retained.groupby('New Vocabulary ID').size().to_dict()
    for old,group in mapping.groupby('Old Vocabulary ID'):
        targets=sorted(set(group['New Vocabulary ID'])-{''})
        excluded=int(group['Disposition'].eq('exclude-bound').sum())
        merged_target=any(len(inbound[target])>1 for target in targets)
        disposition='retired' if not targets else ('alias' if targets != [old] else ('population_changed' if excluded or merged_target else 'unchanged'))
        records.append({'Old Vocabulary ID':old,'New Vocabulary IDs':json.dumps(targets),
                        'Disposition':disposition,'Old Occurrences':len(group),
                        'Retained Occurrences':len(group)-excluded,'Excluded Occurrences':excluded,
                        'New Canonical Occurrences':sum(target_counts[target] for target in targets),
                        'Predecessor IDs':json.dumps(sorted({source for target in targets for source in inbound[target]})),
                        'Requires Identity Review':disposition!='unchanged'})
    return pd.DataFrame(records)


def write_nested_csv(frame, path, *, include_index=False):
    """Stream nested evidence rows rather than materializing whole JSON string columns."""
    import csv
    import gzip
    from .lexicon.evidence import serialize_nested_value
    with gzip.open(path,'wt',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(([frame.index.name or 'index'] if include_index else [])+list(frame.columns))
        for key,row in zip(frame.index,frame.itertuples(index=False,name=None)):
            writer.writerow(([key] if include_index else [])+[serialize_nested_value(value) for value in row])
