"""Independent-pronoun candidate policy v1; see docs/IDENTITY_POLICY.md."""
ALIASES = {
    'PRON:>anaA"': 'PRON:>anaA',
    'PRON:>antum': 'PRON:>antumo',
    'PRON:>antumu': 'PRON:>antumo',
    'PRON:hum': 'PRON:humo',
    'PRON:humu': 'PRON:humo',
    'PRON:n~aHonu': 'PRON:naHonu',
}
POLICY_VERSION = 'independent-pronouns-v1'


def apply_identity_policy(raw, legacy):
    import pandas as pd
    from .build import WORD_KEY
    words = {key: group for key, group in raw.groupby(WORD_KEY)}
    independent_features = {
        '>anaA': '1S', '>anaA"': '1S', '>anta': '2MS',
        '>antum': '2MP', '>antumo': '2MP', '>antumu': '2MP', '>antumaA': '2D',
        'hiYa': '3FS', 'hiyaho': '3FS', 'hum': '3MP', 'humo': '3MP', 'humu': '3MP',
        'humaA': '3D', 'hun~a': '3FP', 'huwa': '3MS', 'naHonu': '1P', 'n~aHonu': '1P',
    }
    prefixes = {'w:CONJ+', 'w:CIRC+', 'w:REM+', 'f:REM+', 'f:CONJ+',
                'f:RSLT+', 'f:SUP+', 'l:EMPH+', 'A:INTG+', 'ha+'}
    object_forms = {'<iy~aAhu':'3MS','<iy~aAhumo':'3MP','<iy~aAka':'2MS',
                    '<iy~aAkumo':'2MP','<iy~aAnaA':'1P','<iy~a`Ya':'1S'}
    bound_features = {
        **dict.fromkeys(['Y','Y^','Ya'], '1S'),
        **dict.fromkeys(['haA','haA^'], '3FS'),
        **dict.fromkeys(['hi','hi.','hi.^','hu','hu,','hu,^'], '3MS'),
        **dict.fromkeys(['him','himo','himu','hum','humo','humu'], '3MP'),
        **dict.fromkeys(['himaA','humaA','humaA^'], '3D'),
        **dict.fromkeys(['hin~a','hun~a'], '3FP'),
        'ka':'2MS', 'ki':'2FS',
        **dict.fromkeys(['kum','kumo','kumu'], '2MP'),
        **dict.fromkeys(['kumaA','kumaA^'], '2D'),
        **dict.fromkeys(['naA','naA^'], '1P'),
    }
    mapping = []
    selected = legacy.copy()
    keep, new_ids = [], []
    for _, row in selected.iterrows():
        old = row['Vocabulary ID']
        coordinate = tuple(row[key] for key in WORD_KEY)
        companions = words[coordinate]
        preceding = companions.loc[companions.Segment < row.Segment]
        bound = row.POS == 'PRON' and preceding.Morphology.isin(['PREFIX|bi+', 'PREFIX|l:P+']).any()
        if row['Morphology Info'].get('Entry Type') != 'STEM':
            raise ValueError('Selected non-STEM entry requires policy adjudication')
        if bound:
            expected = bound_features.get(row.ArabicBuckwalter)
            if not expected or row.Morphology != 'STEM|POS:PRON|' + expected:
                raise ValueError(f'Unadjudicated bound pronoun: {row.ArabicBuckwalter}')
            others = companions.loc[companions.Segment != row.Segment]
            if len(preceding) != len(others) or not others.Morphology.isin({'PREFIX|' + p for p in prefixes | {'bi+', 'l:P+'}}).all():
                raise ValueError(f'Unexpected bound pronoun companion at {coordinate}')
        if row.POS == 'PRON' and not bound:
            info = row['Morphology Info']
            lemma = info.get('Lemma ID')
            expected = object_forms.get(row.ArabicBuckwalter) if lemma else independent_features.get(row.ArabicBuckwalter)
            if lemma and lemma != '<iy~aA':
                raise ValueError('Unexpected independent PRON lemma')
            if not expected or row.Morphology != 'STEM|POS:PRON|' + ('LEM:<iy~aA|' if lemma else '') + expected:
                raise ValueError(f'Unadjudicated independent pronoun: {row.ArabicBuckwalter}')
            others = companions.loc[companions.Segment != row.Segment]
            allowed = {'w:CONJ+', 'f:REM+'} if lemma else prefixes
            if len(preceding) != len(others) or not others.Morphology.isin({'PREFIX|' + p for p in allowed}).all():
                raise ValueError(f'Unexpected independent pronoun companion at {coordinate}')
        new = None if bound else ALIASES.get(old, old)
        keep.append(not bound)
        new_ids.append(new)
        mapping.append({**{key: row[key] for key in WORD_KEY + ['Segment']},
                        'Old Vocabulary ID': old, 'New Vocabulary ID': new or '',
                        'Disposition': 'exclude-bound' if bound else ('alias' if new != old else 'retain'),
                        'Policy Version': POLICY_VERSION})
    selected['Vocabulary ID'] = new_ids
    selected = selected.loc[keep].copy()
    # Synthetic pronoun lemmas are citation evidence, not lexeme identity.
    # Use retained canonical raw form for approved aliases; preserve observed Arabic.
    from .morphology import convert_buckwalter_to_arabic
    canonical = {key:convert_buckwalter_to_arabic(key.split(':',1)[1]) for key in ALIASES.values()}
    aliased = selected['Vocabulary ID'].isin(set(ALIASES.values()))
    selected.loc[aliased, 'Lemma'] = selected.loc[aliased, 'Vocabulary ID'].map(canonical)
    if selected.Lemma.isna().any():
        raise ValueError('Missing canonical pronoun citation evidence')
    return selected, pd.DataFrame(mapping)
