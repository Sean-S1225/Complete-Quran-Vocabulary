"""Order all source-identity occurrences; preferences never discard fallback tiers."""
from difflib import SequenceMatcher
import pandas as pd
from ..context.legacy import surface_identity_key
from ..context.corrected import vocalized_compare_key


def rank_all(group,row):
    result=group.copy()
    if result.empty:return result
    head=surface_identity_key(row['Headword'])
    def numeric(name,default):
        return pd.to_numeric(result[name],errors='coerce').fillna(default) if name in result else pd.Series(default,index=result.index)
    result['_suffix_free']=numeric('SuffixCount',999).eq(0)
    result['_lexical_exact']=result.Arabic.map(surface_identity_key).eq(head)
    result['_whole_exact']=result.get('Quranic Word',result.Arabic).map(surface_identity_key).eq(head)
    result['_single_segment']=numeric('VocabularySegmentCount',999).eq(1)
    result['_prefix_free']=numeric('PrefixCount',999).eq(0)
    nominal=any(pos in {'N','ADJ'} for pos in (row.get('POS',[]) if isinstance(row.get('POS'),list) else str(row.get('POS','')).split(', ')))
    result['_singular']=result.get('Number',pd.Series('',index=result.index)).eq('S') if nominal else False
    key=vocalized_compare_key(row['Headword']) or ''
    result['_similarity']=result.Arabic.map(lambda word:SequenceMatcher(None,key,vocalized_compare_key(word) or '').ratio())
    result['_window']=numeric('Waqf Word Count',999)
    result['_clean']=result.get('Clean Occurrence',pd.Series(False,index=result.index)).fillna(False)
    result['_tier']=numeric('Occurrence Tier',999)
    result=result.sort_values(['_suffix_free','_lexical_exact','_whole_exact','_single_segment','_prefix_free',
        '_singular','_similarity','_window','_clean','_tier','Surah','Ayah','Word','Segment'],
        ascending=[False]*7+[True,False]+[True]*5,kind='stable')
    return result
