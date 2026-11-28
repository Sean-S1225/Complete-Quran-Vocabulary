"""Selected lexical-segment counts, not comprehension coverage."""
import pandas as pd


def frequency_report(occurrences):
    if occurrences['Vocabulary ID'].isna().any():
        raise ValueError('Missing Vocabulary ID')
    frequency = occurrences.groupby('Vocabulary ID').size().rename('Frequency').reset_index()
    frequency = frequency.sort_values(['Frequency','Vocabulary ID'], ascending=[False,True], kind='stable').reset_index(drop=True)
    frequency['Frequency Rank'] = range(1,len(frequency)+1)
    frequency['Cumulative Selected Segment Fraction'] = frequency.Frequency.cumsum()/len(occurrences)
    return frequency


def validate_aggregation(occurrences, expected_pos=None):
    for key, rows in occurrences.groupby('Vocabulary ID'):
        roots = set(rows.Root.dropna()) - {''}
        if len(roots) > 1:
            raise ValueError(f'{key}: conflicting roots')
        derived = rows.Morphology.str.extract(r'\|(\([IVX]+\))(?=\||$)', expand=False).dropna()
        if derived.nunique() > 1:
            raise ValueError(f'{key}: conflicting derived forms')
        if expected_pos is not None and (key not in expected_pos or set(rows.POS) != set(expected_pos[key])):
            raise ValueError(f'{key}: unexpected POS-set change')
        participle = rows.Morphology.str.contains(r'\bPCPL\b', regex=True)
        if participle.nunique() > 1:
            raise ValueError(f'{key}: participle/nonparticiple conflict')
        voice = rows.Morphology.str.extract(r'\|(ACT|PASS)\|PCPL', expand=False).dropna()
        if voice.nunique() > 1:
            raise ValueError(f'{key}: conflicting participle voice')
