"""Display-preserving context spans, D11/P06, and combining-cluster ranking key D18.

Source spans retain original characters, including non-boundary annotations.
Boundary rules do not certify syntactic independence or provide a polished translation.
"""
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
import unicodedata
import pandas as pd
from ..corpus.build import WORD_KEY, validate_coordinates
from ..corpus.orthography import (ALL_WAQF_SIGNS, OTHER_QURAN_SIGNS, VALID_WAQF_BOUNDARIES,
                                 TANZIL_WORD_MERGES, boundary_compare_key, load_tanzil_ayahs)

SIGNS=ALL_WAQF_SIGNS | OTHER_QURAN_SIGNS

@dataclass(frozen=True)
class WordSpan:
    start: int
    end: int
    lexical: str


def lexical_text(text):
    return ''.join(char for char in text if char not in SIGNS)


def tokenize_display(surah,ayah,text):
    """Return exact source, coordinate spans and boundary positions; no display rewrite."""
    tokens=list(re.finditer(r'\S+',text))
    if ayah == 1 and surah not in {1,9}:
        lexical=[match for match in tokens if lexical_text(match.group())]
        if len(lexical)<4 or boundary_compare_key(' '.join(m.group() for m in lexical[:4])).replace(' ','') != boundary_compare_key('بسم الله الرحمن الرحيم').replace(' ',''):
            raise ValueError(f'Expected prefixed basmala missing at {surah}:{ayah}')
        # Retain the exact full source separately; coordinates start after excluded basmala.
        cut=lexical[3].end()
        tokens=[match for match in tokens if match.start()>=cut]
        coordinate_start=cut
    else:
        coordinate_start=0
    words=[];boundaries={};boundary_offsets={}
    for match in tokens:
        raw=match.group(); cleaned=lexical_text(raw)
        if cleaned:
            start=match.start();end=match.end()
            # Edge annotation characters belong in before/after text, not the audio word.
            while start<end and text[start] in SIGNS:start+=1
            while end>start and text[end-1] in SIGNS:end-=1
            words.append(WordSpan(start,end,cleaned))
        for offset,char in enumerate(raw):
            if char not in VALID_WAQF_BOUNDARIES:continue
            position=match.start()+offset
            # Reject a stop inside lexical letters rather than split one audio unit.
            if cleaned and words[-1].start < position < words[-1].end:
                raise ValueError(f'Boundary inside orthographic word at {surah}:{ayah}')
            index=len(words)
            if cleaned and position<words[-1].start:index-=1
            if index:
                boundaries[index]=char
                boundary_offsets[index]=position+1
    for rule in TANZIL_WORD_MERGES.get((surah,ayah),[]):
        keys=[boundary_compare_key(part) for part in rule]
        matches=[i for i in range(len(words)-len(rule)+1)
                 if [boundary_compare_key(w.lexical) for w in words[i:i+len(rule)]]==keys]
        if len(matches)!=1:raise ValueError(f'Expected unique explicit merge at {surah}:{ayah}')
        i=matches[0];first=i+1;last=i+len(rule)
        if any(first<=b<last for b in boundaries):raise ValueError('Merge would cross a valid boundary')
        merged=WordSpan(words[i].start,words[i+len(rule)-1].end,' '.join(w.lexical for w in words[i:i+len(rule)]))
        words=words[:i]+[merged]+words[i+len(rule):]
        shift=len(rule)-1
        boundaries={(b if b<first else first if b<=last else b-shift):mark for b,mark in boundaries.items()}
        boundary_offsets={(b if b<first else first if b<=last else b-shift):offset for b,offset in boundary_offsets.items()}
    if words:
        boundaries.setdefault(len(words),'')
        # All trailing source annotations belong to the final span, even following a stop.
        boundary_offsets[len(words)]=len(text)
    return words,boundaries,boundary_offsets,coordinate_start


def build_context(occurrences,quranmorph,qf,tanzil_path):
    qm=quranmorph.rename(columns={'surah_number':'Surah','verse_number':'Ayah','word_position':'Word'})
    validate_coordinates(qm,WORD_KEY,'QuranMorph context')
    validate_coordinates(qf,WORD_KEY,'QF context')
    if qf.English.isna().any() or qf.English.astype(str).str.strip().eq('').any():raise ValueError('Missing QF gloss (literal None is valid)')
    expected=set(map(tuple,qf[WORD_KEY].to_numpy()))
    if set(map(tuple,qm[WORD_KEY].to_numpy()))!=expected:raise ValueError('QF/QuranMorph context keys disagree')
    gloss=dict(zip(qf[WORD_KEY].itertuples(index=False,name=None),qf.English))
    counts=qm.groupby(['Surah','Ayah']).size()
    ayahs=load_tanzil_ayahs(tanzil_path,qm)
    if set(map(tuple,ayahs[['Surah','Ayah']].to_numpy())) != set(counts.index):raise ValueError('Ayah sets disagree')
    records=[]
    for surah,ayah,text in ayahs.itertuples(index=False,name=None):
        words,boundaries,offsets,source_start=tokenize_display(surah,ayah,text)
        if len(words)!=counts.loc[(surah,ayah)]:raise ValueError(f'Context word count mismatch {surah}:{ayah}')
        first=1;span_start=source_start
        for last in sorted(boundaries):
            span_end=offsets[last]
            support=[str(gloss[(surah,ayah,index)]) for index in range(first,last+1)]
            for index in range(first,last+1):
                word=words[index-1]
                before=text[span_start:word.start]
                target=text[word.start:word.end]
                after=text[word.end:span_end]
                if before+target+after!=text[span_start:span_end]:raise ValueError('Source span reconstruction failed')
                records.append({'Surah':surah,'Ayah':ayah,'Word':index,
                    'Waqf Start Word':first,'Waqf End Word':last,'Waqf Word Count':last-first+1,'Waqf Ending Mark':boundaries[last],
                    'Context Before Arabic':before,'Context Target Arabic':target,'Context After Arabic':after,
                    'Context English':' / '.join(support),'Context Word Glosses':support,
                    'Context Target Lexical Text':word.lexical,'Context Source Text':text,
                    'Context Source Start':span_start,'Context Source End':span_end,
                    'Context Target Start':word.start,'Context Target End':word.end,
                    'Context Policy':'ordinary-stop-or-ayah-v1; paired stops retained unsplit',
                    'Context Semantic Review Required':True,'English Context Kind':'rough orthographic-word gloss support'})
            first=last+1;span_start=span_end
    context=pd.DataFrame(records)
    validate_coordinates(context,WORD_KEY,'Context')
    if set(map(tuple,context[WORD_KEY].to_numpy()))!=expected:raise ValueError('Incomplete context map')
    replace=[c for c in context.columns if c not in WORD_KEY]
    enriched=occurrences.drop(columns=replace,errors='ignore').merge(context,on=WORD_KEY,how='left',validate='many_to_one')
    if enriched['Context Target Arabic'].isna().any():raise ValueError('Missing target context')
    # Canonical word matches the recording's orthographic unit, while lexical segment stays distinct.
    enriched['Quranic Word']=enriched['Context Target Lexical Text']
    return enriched,context


def vocalized_compare_key(text):
    if not isinstance(text,str):return None
    text=text.replace('ـٔ','ء').replace('ـٕ','ء').replace('\u0653','')
    text=unicodedata.normalize('NFC',text).replace('ٱ','ا').replace('\u0670','ا').replace('ـ','')
    standard=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652')
    chars=[];base_count=0
    for char in text:
        if unicodedata.category(char).startswith('L'):
            base_count+=1
        if char=='\u0651' and base_count==1:continue
        if unicodedata.category(char)!='Mn' or char in standard:chars.append(char)
    return re.sub(r'[\u064b\u064c\u064d\u064e\u064f\u0650\u0652]+$','', ''.join(chars))
