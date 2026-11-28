import unittest
from quran_vocab.corpus.orthography import source_letter_key, split_tanzil_ayah


class OrthographyTests(unittest.TestCase):
    def test_encoding_only_normalization(self):
        self.assertEqual(source_letter_key('وَبِٱلْءَاخِرَةِ'),source_letter_key('وَبِٱلْـَٔاخِرَةِ'))
        self.assertEqual(source_letter_key('إِبْرَٰهِۦمَ'),source_letter_key('إِبْرَٰهِـۧمَ'))
        self.assertNotEqual(source_letter_key('رَبِّنَن'),source_letter_key('رَبِّ'))
        self.assertNotEqual(source_letter_key('يَٰصَىٰحِبَىِ'),source_letter_key('يَـٰصَـٰحِبَىِ'))

    def test_explicit_merge_requires_exact_exception(self):
        from quran_vocab.corpus.orthography import apply_tanzil_word_merges
        with self.assertRaises(RuntimeError):
            apply_tanzil_word_merges(37,130,['wrong','tokens'],{})
        words,_=apply_tanzil_word_merges(37,130,['سَلَامٌ','عَلَىٰ','إِلْ','يَاسِينَ'],{4:''})
        self.assertEqual(words[-1],'إِلْ يَاسِينَ')

    def test_count_preserving_source_permutation_rejected(self):
        import tempfile
        from pathlib import Path
        import pandas as pd
        from quran_vocab.corpus.orthography import validated_orthography
        qm=pd.DataFrame({'surah_number':[1,1],'verse_number':[1,1],'word_position':[1,2],
                         'word':['بِسْمِ','اللَّهِ']})
        qac=pd.DataFrame({'Surah':[1,1],'Ayah':[1,1],'Word':[1,2],'Segment':[1,1],'Arabic':['بِسْمِ','اللَّهِ']})
        qf=qac[['Surah','Ayah','Word']].copy()
        with tempfile.TemporaryDirectory() as directory:
            text=Path(directory)/'text.txt';text.write_text('1|1|بِسْمِ اللَّهِ')
            checked,_,_=validated_orthography(qm,qac,qf,text)
            self.assertEqual(checked.word.tolist(),qm.word.tolist())
            swapped=qm.copy();swapped['word']=list(reversed(qm.word.tolist()))
            with self.assertRaises(ValueError):validated_orthography(swapped,qac,qf,text)
            missing=qm.copy();missing.loc[0,'word']=''
            with self.assertRaises(ValueError):validated_orthography(missing,qac,qf,text)
