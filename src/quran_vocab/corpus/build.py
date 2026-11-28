"""Cached 01 extraction. No network, CWD changes or output writes."""
from pathlib import Path
import pandas as pd
from .morphology import ParseMorphology, convert_buckwalter_to_arabic, surahs

WORD_KEY = ['Surah', 'Ayah', 'Word']
SEGMENT_KEY = WORD_KEY + ['Segment']


def validate_coordinates(frame, key, name, unique=True):
    missing = set(key) - set(frame.columns)
    if missing:
        raise ValueError(f'{name}: missing coordinates {missing}')
    for column in key:
        values = frame[column]
        if values.isna().any() or not pd.api.types.is_integer_dtype(values.dtype) or (values < 1).any():
            raise ValueError(f'{name}: coordinates must be non-null positive integers: {column}')
    if (frame.Surah > 114).any():
        raise ValueError(f'{name}: surah outside 1–114')
    if unique and frame.duplicated(key).any():
        raise ValueError(f'{name}: duplicate coordinates (conflicts must not be deduplicated)')


def read_qf(path, *, legacy_na=False):
    frame = pd.read_csv(path, keep_default_na=legacy_na)
    validate_coordinates(frame, WORD_KEY, 'QF')
    for column in ['English', 'Audio', 'Juz', 'Hizb', 'Rub el Hizb']:
        if column not in frame:
            raise ValueError(f'QF: missing {column}')
    if not legacy_na and (frame.English.isna().any() or frame.English.eq('').any()):
        raise ValueError('QF: missing English gloss')
    return frame


def parse_qac(path):
    # QAC v0.4 header length is a versioned input contract, not a generic parser.
    frame = pd.read_csv(path, skiprows=57, sep='\t', header=None, keep_default_na=False,
                        names=['Position','ArabicBuckwalter','POS','Morphology'])
    frame['Arabic'] = frame.ArabicBuckwalter.apply(convert_buckwalter_to_arabic)
    frame['Morphology Info'] = frame.Morphology.apply(ParseMorphology)
    frame[SEGMENT_KEY] = frame.Position.str.strip('()').str.split(':', expand=True).astype(int)
    validate_coordinates(frame, SEGMENT_KEY, 'QAC')
    frame['SurahName'] = frame.Surah.apply(lambda value: surahs[value-1])
    normalized = pd.json_normalize(frame['Morphology Info']).add_prefix('Morph_')
    parquet = pd.concat([frame.drop(columns=['Morphology Info']), normalized], axis=1)
    return frame, parquet


def legacy_vocabulary(frame):
    def include(info):
        return 'Lemma' in info or (info.get('Entry Type') == 'STEM' and info.get('Part of Speech') in {'PRON','DEM','REL'})
    result = frame[frame['Morphology Info'].apply(include)].copy()
    result['Vocabulary ID'] = result.apply(lambda row: row['Morphology Info'].get('Lemma ID', f'{row.POS}:{row.ArabicBuckwalter}'), axis=1)
    result['Lemma'] = result.apply(lambda row: row['Morphology Info'].get('Lemma', row.Arabic), axis=1)
    return result


def build_corpus(qac_path, qf, *, corrected=False):
    raw, normalized = parse_qac(Path(qac_path))
    validate_coordinates(qf, WORD_KEY, 'QF')
    if set(qf.Surah) != set(range(1,115)):
        raise ValueError('QF: incomplete surah set')
    qac_words = set(map(tuple, raw[WORD_KEY].to_numpy()))
    qf_words = set(map(tuple, qf[WORD_KEY].to_numpy()))
    if qac_words != qf_words:
        raise ValueError('QAC/QF coordinate sets disagree')
    selected = legacy_vocabulary(raw)
    if corrected:
        from .identity import apply_identity_policy
        selected, identity_map = apply_identity_policy(raw, selected)
    else:
        identity_map = None
    merged = selected.merge(qf, on=WORD_KEY, how='left', validate='many_to_one', indicator=True)
    if not merged['_merge'].eq('both').all():
        raise ValueError('Unmatched corpus occurrence')
    for field in ['Root','Number','Gender','Person']:
        merged[field] = merged['Morphology Info'].apply(lambda info: info.get(field))
    return normalized, merged, identity_map
