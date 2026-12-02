"""Evidence-bound lexical selection v1. Retrieval never constitutes acceptance.

No fuzzy semantic scoring, suffix stripping, QuranMorph singleton promotion or
cross-entry plural pooling. Unresolved fields remain explicit review candidates.
"""
from collections import Counter
import hashlib
import json
import re
import unicodedata
from pathlib import Path
import pandas as pd

POLICY_VERSION='lexical-evidence-v1'
MANUAL_FIELDS=('Manual Headword','Manual Plural','Manual Definition','Manual Notes','Reviewed')


def blank(value):
    return value is None or (isinstance(value,str) and not value.strip()) or (not isinstance(value,(list,dict,tuple,set)) and bool(pd.isna(value)))


def sequence(value):
    if isinstance(value,(list,tuple,set)):return list(value)
    return [] if blank(value) else [value]


def exact_key(text,*,qac_recitation=False):
    if not isinstance(text,str):return ''
    text=unicodedata.normalize('NFC',text).replace('ـ','').replace('ٱ','ا').replace('\u0670','ا')
    if qac_recitation:
        letters=0;result=[]
        for char in text:
            if unicodedata.category(char).startswith('L'):letters+=1
            if char=='\u0651' and letters==1:continue
            result.append(char)
        text=''.join(result)
    return text


def arabic_lexical(text):
    if not isinstance(text,str) or not text.strip():return False
    letters=[char for char in text if unicodedata.category(char).startswith('L')]
    return bool(letters) and all('\u0600'<=char<='\u06ff' for char in letters) and all(
        char.isspace() or unicodedata.category(char).startswith(('L','M')) for char in text)


def canonical_forms(entry):
    forms=[form.get('form') for form in entry.get('forms',[]) if 'canonical' in form.get('tags',[])]
    # Page text is another recorded candidate, not a substitute for absent vocalization.
    if not forms:forms=[entry.get('word')]
    return list(dict.fromkeys(form for form in forms if arabic_lexical(form)))


def stable_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def bind_entry(entry,snapshot_hash):
    """Entry/sense/form foreign keys bind snapshot and complete original entry content."""
    content_hash=stable_hash(entry)
    entry_id='wikt:'+stable_hash([snapshot_hash,content_hash])
    senses=[]
    for index,sense in enumerate(entry.get('senses',[])):
        senses.append({'id':entry_id+':sense:'+str(index)+':'+stable_hash(sense),
                       'glosses':sense.get('glosses',[]),'tags':sense.get('tags',[]),
                       'raw':sense})
    forms=[]
    for index,form in enumerate(entry.get('forms',[])):
        if 'plural' in form.get('tags',[]):
            forms.append({'id':entry_id+':form:'+str(index)+':'+stable_hash(form),**form})
    return {'id':entry_id,'content_hash':content_hash,'snapshot_hash':snapshot_hash,
            'word':entry.get('word',''),'pos':entry.get('pos',''),
            'canonical_forms':canonical_forms(entry),'senses':senses,'plural_forms':forms,
            'analysis':{},  # no undocumented dictionary-root/form/voice inference
            'source_ref':{'word':entry.get('word'),'lang_code':entry.get('lang_code'),
                          'etymology_number':entry.get('etymology_number')}}


def retrieve_citations(vocabulary,path,snapshot_hash):
    """One streaming full-snapshot scan; no historical first-match/inflection index."""
    wanted=set()
    for _,row in vocabulary.iterrows():
        citation=row.get('QAC Lemma',row.get('Lemma',''))
        wanted.update([exact_key(citation),exact_key(citation,qac_recitation=True)])
    index={}
    with Path(path).open(encoding='utf-8') as stream:
        for line_number,line in enumerate(stream,1):
            entry=json.loads(line)
            keys={exact_key(form) for form in canonical_forms(entry)} & wanted
            if not keys:continue
            candidate=bind_entry(entry,snapshot_hash)
            candidate['source_ref']['line_number']=line_number
            for key in sorted(keys):index.setdefault(key,{})[candidate['id']]=candidate
    return {key:list(entries.values()) for key,entries in index.items()}


def morphology_signature(row,occurrences):
    forms=sorted(set(occurrences.Morphology.str.findall(r'\(([IVX]+)\)').explode().dropna()))
    return {'root':str(row.get('Root','')) if not blank(row.get('Root')) else '',
            'pos':sorted(sequence(row.get('POS'))),'derived_forms':forms,
            'participle':bool(row.get('IsParticiple',False)),
            'participle_type':str(row.get('ParticipleType','')) if not blank(row.get('ParticipleType')) else ''}


def assess_candidate(row,candidate,morphology,*,adjudicated_analysis=None):
    citation=row.get('QAC Lemma',row.get('Lemma',''))
    reasons=[];missing=[]
    source_keys={exact_key(citation),exact_key(citation,qac_recitation=True)}
    matching=[form for form in candidate['canonical_forms'] if exact_key(form) in source_keys]
    if not matching:reasons.append('canonical_citation_mismatch')
    pos=set(sequence(row.get('POS')));dictionary_pos=candidate.get('pos')
    allowed={'V':{'verb'},'PN':{'name'},'N':{'noun','adj','num'},'ADJ':{'noun','adj'},
             'PRON':{'pron'},'DEM':{'pron','det'},'REL':{'pron'},'P':{'prep'},'CONJ':{'conj'}}
    if not pos or any(part not in allowed for part in pos):missing.append('unmapped_pos')
    elif not any(dictionary_pos in allowed[part] for part in pos):reasons.append('pos_conflict')
    if 'PN' in pos and dictionary_pos!='name':reasons.append('proper_name_conflict')
    analysis=adjudicated_analysis if adjudicated_analysis is not None else candidate.get('analysis',{})
    # Structured evidence only; no derivation of root/voice from spelling or fuzzy English.
    for source_field,target_field in [('root','root'),('derived_forms','derived_forms'),('participle','participle'),('participle_type','participle_type')]:
        value=morphology.get(source_field)
        required=bool(value) or (source_field=='participle' and morphology.get('participle'))
        if target_field in analysis:
            if value and analysis[target_field]!=value:reasons.append(source_field+'_conflict')
            elif source_field=='participle' and analysis[target_field]!=value:reasons.append('participle_conflict')
        elif required:missing.append('dictionary_'+target_field+'_unknown')
    # Finite established feature: elative must not become positive adjective.
    if str(row.name)=='>aTohar' and any(exact_key(f)==exact_key('طَاهِر') for f in candidate['canonical_forms']):
        reasons.append('established_comparative_conflict')
    return {'entry_id':candidate['id'],'status':'rejected' if reasons else ('unresolved' if missing else 'compatible_candidate'),
            'reasons':reasons,'missing_features':missing,'matching_citations':matching,
            'routes':[{'route':'qac_lemma_exact','query':citation,'initial_recitation_key_allowed':True}]}


def manual_issues(field,value):
    if blank(value):return []
    value=str(value).strip();issues=[]
    if value in {':skip',':clear',':quit',':q',':save'}:issues.append('reserved_command_in_content')
    if field in {'Manual Headword','Manual Plural'}:
        if not arabic_lexical(value.replace('/',' ').replace(';',' ')):issues.append('malformed_arabic_field')
        letters=[char for char in value if unicodedata.category(char).startswith('L')]
        if len(letters)>1 and letters[-1]==letters[-2]:issues.append('suspicious_terminal_base_repeat')
    if field=='Manual Definition' and any('\u0600'<=c<='\u06ff' for c in value):issues.append('arabic_in_english_definition')
    if '<' in value or '>' in value:issues.append('markup_in_content')
    return issues


def validate_acceptance(vocabulary_id,record,row,morphology,candidates,snapshot_hash):
    if record.get('vocabulary_id')!=vocabulary_id or record.get('policy_version')!=POLICY_VERSION:
        raise ValueError('Acceptance vocabulary/policy mismatch')
    if record.get('snapshot_hash')!=snapshot_hash or record.get('morphology')!=morphology:
        raise ValueError('Stale source/morphology acceptance')
    if not record.get('adjudicator') or not record.get('evidence_refs'):
        raise ValueError('Acceptance requires attributed evidence adjudication')
    candidate=next((c for c in candidates if c['id']==record.get('entry_id')),None)
    if candidate is None or record.get('entry_content_hash')!=candidate['content_hash']:
        raise ValueError('Accepted entry reference does not resolve')
    assessment=assess_candidate(row,candidate,morphology,adjudicated_analysis=record.get('entry_analysis'))
    if assessment['status']!='compatible_candidate':raise ValueError('Accepted identity contradicts or lacks required morphology evidence')
    citation=record.get('citation')
    if citation not in assessment['matching_citations']:raise ValueError('Accepted citation not compatible with source citation')
    sense_ids=record.get('sense_ids',[])
    sense_lookup={sense['id']:sense for sense in candidate['senses']}
    if not isinstance(sense_ids,list) or not set(sense_ids)<=set(sense_lookup):raise ValueError('Unknown accepted sense')
    selected_senses=[sense_lookup[key] for key in sense_ids]
    form_ids=record.get('plural_form_ids',[])
    forms={form['id']:form for form in candidate['plural_forms']}
    if not isinstance(form_ids,list) or not set(form_ids)<=set(forms):raise ValueError('Unknown or foreign plural form')
    if form_ids and (not sense_ids or not record.get('plural_relation_evidence')):raise ValueError('Plural requires adjudicated sense/relation')
    bad_tags={'dual','singular','accusative','genitive','construct','definite','indefinite','oblique'}
    plurals=[]
    for key in form_ids:
        form=forms[key]
        if 'plural' not in form.get('tags',[]) or set(form.get('tags',[])) & bad_tags or not arabic_lexical(form.get('form')):
            raise ValueError('Plural selection is not an eligible lexical plural')
        plurals.append(form['form'])
    definitions=[]
    for sense in selected_senses:
        relation_tags={'form-of','alt-of','inflection-template','inflection-of','alternative','abbreviation'}
        raw=sense.get('raw',{})
        if raw.get('form_of') or raw.get('alt_of') or set(sense.get('tags',[])) & relation_tags or any(re.match(r'^(?:active participle|passive participle|verbal noun|plural|dual|alternative form|inflection) of\b',str(g),re.I) for g in sense.get('glosses',[])):
            raise ValueError('Relation-only dictionary sense is not an accepted lexical definition')
        glosses=[g for g in sense['glosses'] if isinstance(g,str) and g.strip()]
        if not glosses:raise ValueError('Selected sense has no lexical gloss')
        definitions.extend(glosses)
    return candidate,citation,list(dict.fromkeys(definitions)),list(dict.fromkeys(plurals))


def resolve_lexical_fields(vocabulary,manual,occurrences,citation_index,snapshot_hash,accepted_records=None):
    accepted_records=accepted_records or {}
    if manual.index.name!='Vocabulary ID' and 'Vocabulary ID' in manual:manual=manual.set_index('Vocabulary ID')
    if not manual.index.is_unique:raise ValueError('Duplicate manual Vocabulary ID')
    if not vocabulary.index.is_unique:raise ValueError('Duplicate vocabulary ID')
    if set(accepted_records)-set(vocabulary.index):raise ValueError('Acceptance record for absent vocabulary ID')
    groups={key:group for key,group in occurrences.groupby('Vocabulary ID')}
    work=vocabulary.copy();manual_columns=[c for c in MANUAL_FIELDS if c in manual]
    if set(MANUAL_FIELDS)-set(manual_columns):raise ValueError('Incomplete legacy review schema')
    work=work.drop(columns=manual_columns,errors='ignore').join(manual[manual_columns],how='left')
    results=[]
    for vocabulary_id,row in work.iterrows():
        group=groups[vocabulary_id];morphology=morphology_signature(row,group)
        citation=row.get('QAC Lemma',row.get('Lemma',''))
        candidates={c['id']:c for key in sorted({exact_key(citation),exact_key(citation,qac_recitation=True)}) for c in citation_index.get(key,[])}
        candidates=dict(sorted(candidates.items()))
        assessments=[assess_candidate(row,c,morphology) for c in candidates.values()]
        reasons=['expert_lexical_review_required','word_gloss_is_not_segment_definition','context_semantics_unverified','audio_identity_unverified']
        headword=citation;definition='';plural=''
        hs='QAC source citation (unverified)';ds='Unresolved';ps='Unresolved (not absence)'
        statuses={'headword':'source_citation_unverified','definition':'unresolved','plural':'unresolved'}
        legacy=str(row.get('Reviewed','')).strip().lower() in {'true','1','yes','y'}
        quarantine={}
        if legacy:reasons.append('legacy_manual_pending_confirmation')
        for field,output in [('Manual Headword','headword'),('Manual Definition','definition'),('Manual Plural','plural')]:
            value=row.get(field,'');issues=manual_issues(field,value)
            if issues:
                quarantine[field]={'raw':value,'reasons':issues};reasons.extend(field+':'+issue for issue in issues)
            elif legacy and not blank(value):
                if output=='headword':headword=str(value).strip();hs='Legacy manual preview (unconfirmed)'
                elif output=='definition':definition=str(value).strip();ds='Legacy manual preview (unconfirmed)'
                else:plural=str(value).strip();ps='Legacy manual preview (unconfirmed)'
                statuses[output]='legacy_manual_pending_confirmation'
        entry_id='';sense_ids=[];form_ids=[]
        record=accepted_records.get(vocabulary_id)
        if record is not None:
            candidate,headword,definitions,plurals=validate_acceptance(vocabulary_id,record,row,morphology,list(candidates.values()),snapshot_hash)
            definition='; '.join(definitions);plural=' / '.join(plurals)
            hs='Adjudicated Wiktionary entry';ds='Adjudicated entry senses' if definitions else 'Unresolved'
            ps='Adjudicated dictionary supplement' if plurals else 'Unresolved (not absence)'
            statuses={'headword':'accepted','definition':'accepted' if definitions else 'unresolved','plural':'accepted' if plurals else 'unresolved'}
            if all(status=='accepted' for status in statuses.values()):reasons.remove('expert_lexical_review_required')
            entry_id=candidate['id'];sense_ids=record.get('sense_ids',[]);form_ids=record.get('plural_form_ids',[])
        word_evidence=[{'coordinate':[int(r.Surah),int(r.Ayah),int(r.Word),int(r.Segment)],
                        'word_gloss':str(r.English),'lexical_form':r.Arabic,
                        'tier':int(group.loc[index,'Occurrence Tier']),
                        'morphology':r.Morphology,
                        'segment_allocation':'unresolved' if int(group.loc[index,'VocabularySegmentCount'])>1 else 'word-level only'}
                       for index,r in zip(group.index,group.itertuples(index=False))]
        if group.VocabularySegmentCount.gt(1).any():reasons.append('multi_segment_word_gloss_allocation_unresolved')
        if not record:reasons.append('no_evidence_bound_acceptance')
        results.append({'Headword':headword,'Headword Source':hs,'Definition':definition,'Definition Source':ds,
            'Definition Match Score':None,'Plural':plural,'Plural Source':ps,'Auto QA Flag':True,
            'Reviewed':False,'Legacy Reviewed':legacy,'Lexical Field Status':statuses,
            'Accepted Entry ID':entry_id,'Accepted Sense IDs':sense_ids,'Accepted Plural Form IDs':form_ids,
            'Candidate Assessments':assessments,'Dictionary Candidate Evidence':list(candidates.values()),
            'Raw Word Gloss Evidence':word_evidence,'All Tier Word Gloss Counts':dict(Counter(group.English)),
            'Manual Quarantine':quarantine,'Legacy Manual Record':manual.loc[vocabulary_id].to_dict() if vocabulary_id in manual.index else {},'Review Reasons':list(dict.fromkeys(reasons)),
            'Morphology Signature':morphology,'Lexical Policy Version':POLICY_VERSION})
    resolved=pd.DataFrame(results,index=work.index)
    work=work.drop(columns=resolved.columns.intersection(work.columns),errors='ignore').join(resolved)
    return work
