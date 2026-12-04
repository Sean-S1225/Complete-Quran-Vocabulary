"""Offline review-candidate finalization; no production acceptance is inferred."""
from pathlib import Path
import pandas as pd
from .legacy import prepare_inputs_legacy,finish_legacy
from ..context.corrected import build_context,vocalized_compare_key
from ..context.legacy import select_examples_legacy
from ..context.render import context_html
from ..corpus.build import WORD_KEY,validate_coordinates
from ..lexicon.selection import resolve_lexical_fields

EXTRA_FIELDS=['Legacy Reviewed','Lexical Field Status','Accepted Entry ID','Accepted Sense IDs',
              'Accepted Plural Form IDs','Candidate Assessments','Dictionary Candidate Evidence',
              'Raw Word Gloss Evidence','All Tier Word Gloss Counts','Manual Quarantine',
              'Legacy Manual Record','Review Reasons','Morphology Signature','Lexical Policy Version']


def finalize_corrected(vocabulary,occurrences,manual,quranmorph,qf,tanzil_path,
                       *,citation_index,snapshot_hash,accepted_records=None,review_store=None):
    qm=quranmorph.rename(columns={'surah_number':'Surah','verse_number':'Ayah','word_position':'Word'})
    validate_coordinates(qm,WORD_KEY,'finalize QuranMorph')
    if qm.word.isna().any() or qm.word.astype(str).str.strip().eq('').any():raise ValueError('Missing orthographic token')
    if 'Vocabulary ID' in manual and manual['Vocabulary ID'].duplicated().any():raise ValueError('Duplicate manual ID')
    vocabulary,enriched,legacy_manual=prepare_inputs_legacy(vocabulary,occurrences,manual,quranmorph)
    enriched,context=build_context(enriched,quranmorph,qf,Path(tanzil_path))
    work=resolve_lexical_fields(vocabulary,legacy_manual,enriched,citation_index,snapshot_hash,accepted_records)
    if review_store is not None:
        from ..review.decisions import apply_decisions
        work=apply_decisions(work,review_store)
    work=select_examples_legacy(work,enriched,vocalized_key=vocalized_compare_key)
    selected=work[['Example Surah','Example Ayah','Example Word','Example Segment']].rename(
        columns={'Example Surah':'Surah','Example Ayah':'Ayah','Example Word':'Word','Example Segment':'Segment'})
    selected['Vocabulary ID']=selected.index
    lookup=enriched.set_index(['Vocabulary ID']+WORD_KEY+['Segment'],verify_integrity=True)
    additional=[]
    for _,key in selected.iterrows():
        source=lookup.loc[tuple(key[column] for column in ['Vocabulary ID']+WORD_KEY+['Segment'])]
        additional.append({
            # Display the complete word gloss, never regex-cleaned evidence as verified segment meaning.
            'Occurrence Gloss':source['English'],'Occurrence Gloss Kind':'raw orthographic-word support',
            'Heuristic Segment Gloss':source.get('Cleaned English',''),
            **{column:source[column] for column in ['Context Source Text','Context Source Start','Context Source End',
                'Context Target Start','Context Target End','Context Policy','Context Semantic Review Required',
                'Context Word Glosses','English Context Kind','Context Target Lexical Text']}})
    additional=pd.DataFrame(additional,index=work.index)
    work=work.drop(columns=additional.columns.intersection(work.columns),errors='ignore').join(additional)
    work['Context HTML']=work.apply(context_html,axis=1)
    work,final=finish_legacy(work,enriched)
    for column in EXTRA_FIELDS+list(additional.columns)+['Context HTML']:
        if column not in final:final[column]=work[column]
    # No source/manual approval or audio status is promoted into a trusted card here.
    final['Release Ready']=False
    return work,final,enriched,context
