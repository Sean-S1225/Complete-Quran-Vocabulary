"""Verify offline review-candidate synchronization/provenance, not semantic/audio certification."""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import pandas as pd
from quran_vocab.pipeline import digest
from quran_vocab.context.corrected import SIGNS
from quran_vocab.lexicon.selection import manual_issues


def verify(root,evidence,result):
    manifest=json.loads((result/'manifest.json').read_text())
    for name,value in manifest['output_hashes'].items():
        if digest(result/name)!=value:raise ValueError(f'Artifact hash mismatch {name}')
    for name,value in manifest['source_hashes'].items():
        if name=='acceptance_ledger':continue
        if digest(root/name)!=value:raise ValueError(f'Source changed {name}')
    if digest(evidence/'manifest.json')!=manifest['upstream_manifest_sha256']:raise ValueError('Upstream manifest changed')
    final=pd.read_pickle(result/'review_candidates.pkl')
    context=pd.read_pickle(result/'context_map.pkl')
    occurrences=pd.read_pickle(evidence/'vocabulary_occurrences_frozen.pkl')
    upstream=pd.read_pickle(evidence/'vocabulary_frozen.pkl')
    qf=pd.read_csv(root/'QF_Database.csv',keep_default_na=False)
    manual=pd.read_csv(root/'manual_lexeme_review.csv',keep_default_na=False,encoding='utf-8-sig').set_index('Vocabulary ID')
    if not final.index.equals(upstream.index):raise ValueError('Lexical ID/order changed during finalize')
    if context.duplicated(['Surah','Ayah','Word']).any():raise ValueError('Duplicate context coordinate')
    qf_gloss=qf.set_index(['Surah','Ayah','Word']).English.to_dict()
    by_coordinate=context.set_index(['Surah','Ayah','Word'])
    source_signs=Counter();span_count=0
    for (surah,ayah),group in context.groupby(['Surah','Ayah']):
        spans=group.drop_duplicates(['Context Source Start','Context Source End']).sort_values('Context Source Start')
        text=spans.iloc[0]['Context Source Text'];start=int(spans.iloc[0]['Context Source Start']);end=start;parts=[]
        for _,span in spans.iterrows():
            if int(span['Context Source Start'])!=end:raise ValueError('Gap/overlap between source windows')
            end=int(span['Context Source End'])
            first,last=int(span['Waqf Start Word']),int(span['Waqf End Word'])
            expected_glosses=[str(qf_gloss[(surah,ayah,word)]) for word in range(first,last+1)]
            if span['Context Word Glosses']!=expected_glosses or span['Context English']!=' / '.join(expected_glosses):
                raise ValueError('Context word-gloss allocation/order mismatch')
            parts.append(span['Context Before Arabic']+span['Context Target Arabic']+span['Context After Arabic'])
        reconstructed=''.join(parts)
        if end!=len(text) or reconstructed!=text[start:]:raise ValueError('Source window reconstruction mismatch')
        source_signs.update(char for char in reconstructed if char in SIGNS);span_count+=len(spans)
    lookup=occurrences.set_index(['Vocabulary ID','Surah','Ayah','Word','Segment'],verify_integrity=True)
    fields=['Headword','Definition','Plural']
    quarantine=Counter();accepted=0;legacy=0;raw_evidence=0
    for key,row in final.iterrows():
        coordinate=tuple(int(row[column]) for column in ['Example Surah','Example Ayah','Example Word','Example Segment'])
        source=lookup.loc[(key,)+coordinate]
        ctx=by_coordinate.loc[coordinate[:3]]
        if row['Lexical Occurrence']!=source.Arabic:raise ValueError('Wrong lexical segment')
        if row['Quranic Form']!=ctx['Context Target Lexical Text']:raise ValueError('Wrong audio/display orthographic unit')
        if row['Occurrence Gloss']!=source.English:raise ValueError('Raw word gloss lost')
        if row['Example Reference']!=f'{coordinate[0]}:{coordinate[1]}':raise ValueError('Reference mismatch')
        expected_audio=f'wbw/{coordinate[0]:03d}_{coordinate[1]:03d}_{coordinate[2]:03d}.mp3'
        if row['Audio Path']!=expected_audio:raise ValueError('Planned audio coordinate mismatch')
        for field in ['Context Before Arabic','Context Target Arabic','Context After Arabic','Context English']:
            if row[field]!=ctx[field]:raise ValueError('Selected context/gloss desynchronized')
        visible=html.unescape(re.sub(r'</?span[^>]*>','',row['Context HTML']))
        if visible!=ctx['Context Source Text'][int(ctx['Context Source Start']):int(ctx['Context Source End'])]:
            raise ValueError('HTML source-span reconstruction mismatch')
        if len(row['Raw Word Gloss Evidence'])!=int(row.Frequency):raise ValueError('Discarded occurrence evidence')
        if sum(row['All Tier Word Gloss Counts'].values())!=int(row.Frequency):raise ValueError('Tier evidence count mismatch')
        raw_evidence+=len(row['Raw Word Gloss Evidence'])
        legacy+=int(bool(row['Legacy Reviewed']))
        for field,record in row['Manual Quarantine'].items():
            quarantine.update(record['reasons'])
            if field in row['Legacy Manual Record'] and row['Legacy Manual Record'][field]!=record['raw']:
                raise ValueError('Quarantined value not preserved')
        if row['Legacy Manual Record'] and row['Legacy Manual Record']!=manual.loc[key].to_dict():raise ValueError('Legacy record mutated')
        if row['Accepted Entry ID']:
            accepted+=1
        else:
            if row['Definition'] and not row['Definition Source'].startswith('Legacy manual preview'):raise ValueError('Unsupported definition promoted')
            if row['Plural'] and not row['Plural Source'].startswith('Legacy manual preview'):raise ValueError('Unsupported plural promoted')
        if not bool(row['Auto QA Flag']) or 'NeedsReview' not in row.Tags.split():raise ValueError('Unverified candidate hidden from review')
        if not bool(row['Release Ready']) is False:raise ValueError('Unexpected release readiness')
        for tag_prefix,column,width in [('Surah','Surah',3),('Juz','Juz',2),('Hizb','Hizb',3),('Rub','Rub el Hizb',3)]:
            values=occurrences.loc[occurrences['Vocabulary ID'].eq(key),column].dropna().unique()
            expected_tags={f'Quran::{tag_prefix}::{int(value):0{width}d}' for value in values}
            actual={tag for tag in row.Tags.split() if tag.startswith(f'Quran::{tag_prefix}::')}
            if actual!=expected_tags:raise ValueError('Location-tag population mismatch')
    if raw_evidence!=len(occurrences):raise ValueError('Incomplete all-tier evidence')
    if final['Audio Available'].notna().any():raise ValueError('Unexpected online availability claim')
    # These exact audit examples must never surface in accepted lexical fields.
    forbidden={'qaAnit':['قُنَّة','قُنَن','قِنَان','قُنُون'], 'kita`biY':['كُتُبِيّ','كُتُبِيُّون'],
               'xa`liq':['creation','أَخْلَاق','خِلَق','خُلْقَان'],'galoY':['أَغْلَال'],'xizoY':['خُزُوز'],
               'rijoz':[':skip']}
    for key,bad in forbidden.items():
        if key not in final.index:raise ValueError('Regression lexeme lost')
        values=[str(final.loc[key,field]) for field in fields]
        if any(item in value for item in bad for value in values):raise ValueError(f'Known wrong association survived: {key}')
    result_report={'verdict':'PASS structural/provenance/context gold checks; semantic/audio acceptance remains open',
        'lexemes':len(final),'included_segments':len(occurrences),'contexts':len(context),'source_windows':span_count,
        'all_tier_word_evidence_rows':raw_evidence,'source_annotation_counts':dict(source_signs),
        'legacy_reviewed_previews':legacy,'accepted_dictionary_entries':accepted,
        'quarantine_reason_counts':dict(quarantine),'requires_review':int(final['Auto QA Flag'].sum()),
        'parent_manifest_sha256':digest(result/'manifest.json'),'verification_tool_sha256':digest(Path(__file__))}
    (result/'verification.json').write_text(json.dumps(result_report,indent=2,ensure_ascii=False))
    print(json.dumps(result_report,indent=2,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('evidence',type=Path);p.add_argument('result',type=Path)
    args=p.parse_args();verify(args.root,args.evidence,args.result)
