"""Coordinate-only Tanzil tokenization extracted from 04 c4.

Not learner-facing context: annotation display repair remains D11/step7+.
"""
import re
import unicodedata
import pandas as pd

WAQF_CONTINUE_PREFERRED = 'ۖ'
WAQF_STOP_PREFERRED = 'ۗ'
WAQF_REQUIRED = 'ۘ'
WAQF_NO_STOP = 'ۙ'
WAQF_PERMISSIBLE = 'ۚ'
WAQF_INTERCHANGEABLE = 'ۛ'
VALID_WAQF_BOUNDARIES = {WAQF_CONTINUE_PREFERRED, WAQF_STOP_PREFERRED, WAQF_REQUIRED, WAQF_PERMISSIBLE}
ALL_WAQF_SIGNS = {WAQF_CONTINUE_PREFERRED, WAQF_STOP_PREFERRED, WAQF_REQUIRED, WAQF_NO_STOP, WAQF_PERMISSIBLE, WAQF_INTERCHANGEABLE}
OTHER_QURAN_SIGNS = {'ۜ', '۞', '۩'}
TANZIL_WORD_MERGES = {(2, 181): [('بَعْدَ', 'مَا')], (8, 6): [('بَعْدَ', 'مَا')], (13, 37): [('بَعْدَ', 'مَا')], (37, 130): [('إِلْ', 'يَاسِينَ')]}

def boundary_compare_key(text):
    """
    Arabic comparison key used only to locate the explicit
    word-boundary overrides above.

    Removes vocalization/Qur'anic marks while preserving letters.
    """
    if not isinstance(text, str):
        return ''
    text = unicodedata.normalize('NFD', text)
    text = text.replace('ٱ', 'ا').replace('ى', 'ي').replace('ـ', '')
    return ''.join((char for char in text if unicodedata.category(char) != 'Mn' and char not in ALL_WAQF_SIGNS and (char not in OTHER_QURAN_SIGNS)))

def apply_tanzil_word_merges(surah, ayah, words, boundary_after):
    """
    Apply the small set of audited Tanzil/QuranMorph word-boundary
    reconciliations while preserving the learner-facing Tanzil text.

    Also remaps pause-boundary positions after a merge.
    """
    rules = TANZIL_WORD_MERGES.get((surah, ayah), [])
    if not rules:
        return (words, boundary_after)
    current_words = list(words)
    current_boundaries = dict(boundary_after)
    for rule in rules:
        rule_keys = [boundary_compare_key(part) for part in rule]
        match_start = None
        for start in range(0, len(current_words) - len(rule) + 1):
            candidate_keys = [boundary_compare_key(part) for part in current_words[start:start + len(rule)]]
            if candidate_keys == rule_keys:
                match_start = start
                break
        if match_start is None:
            raise RuntimeError(f"Expected Tanzil word-boundary override was not found at {surah}:{ayah}: {' | '.join(rule)}")
        old_start_pos = match_start + 1
        old_end_pos = match_start + len(rule)
        internal_boundaries = [position for position in current_boundaries if old_start_pos <= position < old_end_pos]
        if internal_boundaries:
            raise RuntimeError(f'Cannot merge Tanzil words across a waqf boundary at {surah}:{ayah}; positions {internal_boundaries}')
        merged_display = ' '.join(current_words[match_start:match_start + len(rule)])
        new_words = current_words[:match_start] + [merged_display] + current_words[match_start + len(rule):]
        shift = len(rule) - 1
        new_boundaries = {}
        for old_position, mark in current_boundaries.items():
            if old_position < old_start_pos:
                new_position = old_position
            elif old_position <= old_end_pos:
                new_position = old_start_pos
            else:
                new_position = old_position - shift
            new_boundaries[new_position] = mark
        current_words = new_words
        current_boundaries = new_boundaries
    return (current_words, current_boundaries)

def load_tanzil_ayahs(path, quranmorph_words):
    """
    Return one row per ayah with columns:
        Surah, Ayah, Tanzil Text

    Supports both:
      1) plain Tanzil text: one ayah per line
      2) surah|ayah|text
    """
    raw_lines = path.read_text(encoding='utf-8').splitlines()
    lines = [line.strip() for line in raw_lines if line.strip() and (not line.lstrip().startswith('#'))]
    pipe_pattern = re.compile('^(\\d+)\\|(\\d+)\\|(.*)$')
    pipe_matches = [pipe_pattern.match(line) for line in lines]
    if lines and all((match is not None for match in pipe_matches)):
        rows = [{'Surah': int(match.group(1)), 'Ayah': int(match.group(2)), 'Tanzil Text': match.group(3).strip()} for match in pipe_matches]
        result = pd.DataFrame(rows)
    else:
        ayah_keys = quranmorph_words[['Surah', 'Ayah']].drop_duplicates().sort_values(['Surah', 'Ayah']).reset_index(drop=True)
        if len(lines) != len(ayah_keys):
            raise ValueError(f"Could not align quran-simple.txt to the Qur'an. Found {len(lines)} text lines but expected {len(ayah_keys)} ayahs. Use Tanzil plain text or surah|ayah|text format.")
        result = ayah_keys.copy()
        result['Tanzil Text'] = lines
    assert not result.duplicated(['Surah', 'Ayah']).any()
    return result

def split_tanzil_ayah(surah, ayah, text):
    """
    Parse one Tanzil ayah into lexical words and usable
    pause boundaries.

    Returns:
        words:
            list of lexical word strings

        boundary_after:
            {word_position: pause_mark}

    A boundary at the end of the ayah is always added.
    """
    tokens = text.split()
    if ayah == 1 and surah not in {1, 9}:
        lexical_seen = 0
        cut_index = 0
        for token_index, token in enumerate(tokens):
            cleaned = ''.join((char for char in token if char not in ALL_WAQF_SIGNS and char not in OTHER_QURAN_SIGNS))
            if cleaned:
                lexical_seen += 1
            if lexical_seen == 4:
                cut_index = token_index + 1
                break
        if lexical_seen == 4:
            tokens = tokens[cut_index:]
    words = []
    boundary_after = {}
    last_word_position = 0
    for token in tokens:
        marks = [char for char in token if char in ALL_WAQF_SIGNS]
        cleaned = ''.join((char for char in token if char not in ALL_WAQF_SIGNS and char not in OTHER_QURAN_SIGNS))
        if cleaned:
            words.append(cleaned)
            last_word_position = len(words)
        for mark in marks:
            if mark in VALID_WAQF_BOUNDARIES and last_word_position > 0:
                boundary_after[last_word_position] = mark
    if words:
        boundary_after.setdefault(len(words), '')
    words, boundary_after = apply_tanzil_word_merges(surah, ayah, words, boundary_after)
    return (words, boundary_after)


def source_letter_key(text):
    """Audit encoding comparison only; never dictionary identity normalization."""
    text = str(text).replace('ـٔ','ء').replace('ـٕ','ء').replace('ٱ','ا').replace('ى','ي').replace('ـ','').replace(' ','')
    return ''.join(char for char in unicodedata.normalize('NFD',text)
                   if unicodedata.category(char) != 'Mn' and char not in '۞۩ۜۥۦ')


def validated_orthography(quranmorph, qac, qf, tanzil_path):
    """Replace auxiliary token strings only; preserve exact raw source and mismatch inventory."""
    from .build import WORD_KEY, validate_coordinates
    source = quranmorph.rename(columns={'surah_number':'Surah','verse_number':'Ayah','word_position':'Word'})
    validate_coordinates(source, WORD_KEY, 'QuranMorph')
    expected = set(map(tuple,qf[WORD_KEY].to_numpy()))
    if set(map(tuple,source[WORD_KEY].to_numpy())) != expected:
        raise ValueError('QuranMorph/QF coordinate set mismatch')
    counts = source.groupby(['Surah','Ayah']).size()
    ayahs = load_tanzil_ayahs(tanzil_path,source)
    if set(map(tuple,ayahs[['Surah','Ayah']].to_numpy())) != set(counts.index):
        raise ValueError('Tanzil ayah set mismatch')
    tokens = {}
    for surah,ayah,text in ayahs.itertuples(index=False,name=None):
        # Reject an unexpected basmala convention instead of blindly cutting four words.
        if ayah == 1 and surah not in {1,9}:
            first_four = ' '.join(text.split()[:4])
            if boundary_compare_key(first_four).replace(' ','') != boundary_compare_key('بسم الله الرحمن الرحيم').replace(' ',''):
                raise ValueError(f'Expected prefixed basmala absent at {surah}:{ayah}')
        words,_ = split_tanzil_ayah(surah,ayah,text)
        if len(words) != counts.loc[(surah,ayah)]:
            raise ValueError(f'Tanzil word count mismatch at {surah}:{ayah}')
        tokens.update({(surah,ayah,i):word for i,word in enumerate(words,1)})
    if set(tokens) != expected:
        raise ValueError('Tanzil/QF coordinate set mismatch')
    qac_words = qac.sort_values(WORD_KEY+['Segment']).groupby(WORD_KEY).Arabic.agg(''.join)
    residuals=[]
    # Known audited source spelling residuals; never silently expand this allowlist.
    known_residuals={(12,39,1),(12,41,1)}
    for coordinate,word in tokens.items():
        raw=qac_words.loc[coordinate]
        if source_letter_key(raw) != source_letter_key(word):
            residuals.append(coordinate)
    unknown=set(residuals)-known_residuals
    if unknown:
        raise ValueError(f'Unreviewed QAC/Tanzil textual residuals: {sorted(unknown)[:20]}')
    result=quranmorph.copy()
    result['Raw QuranMorph Word']=result.word
    coordinates=list(source[WORD_KEY].itertuples(index=False,name=None))
    result['word']=[tokens[key] for key in coordinates]
    result['Orthography Source']='Tanzil coordinate map (not context display)'
    differences=[]
    ordinary_alef_residuals={(43,2,1),(44,2,1)}
    for key,raw,new in zip(coordinates,result['Raw QuranMorph Word'],result.word):
        if not isinstance(raw,str) or not raw.strip():
            raise ValueError(f'Missing QuranMorph token at {key}')
        letters_differ=source_letter_key(raw) != source_letter_key(new)
        known_nun=raw.endswith('نَن') and source_letter_key(raw[:-3]) == source_letter_key(new)
        if letters_differ and not known_nun and key not in known_residuals | ordinary_alef_residuals:
            raise ValueError(f'Unreviewed QuranMorph/Tanzil textual residual at {key}')
        if raw != new:
            differences.append({'Surah':key[0],'Ayah':key[1],'Word':key[2],
                                'Raw QuranMorph Word':raw,'Validated Word':new,
                                'Extra Nun Anomaly':known_nun,
                                'Letter Difference':letters_differ})
    return result,pd.DataFrame(differences),residuals
