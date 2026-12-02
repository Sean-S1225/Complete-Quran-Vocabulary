"""Exact source-span/word-gloss tests, not syntactic or recitation certification."""
import html
from pathlib import Path
import tempfile
import unittest
import pandas as pd
from quran_vocab.context.corrected import build_context,tokenize_display,vocalized_compare_key

class DisplayContextTests(unittest.TestCase):
    def tables(self,words):
        qm=pd.DataFrame({'surah_number':[1]*len(words),'verse_number':[1]*len(words),
                         'word_position':range(1,len(words)+1),'word':words})
        qf=pd.DataFrame({'Surah':[1]*len(words),'Ayah':[1]*len(words),'Word':range(1,len(words)+1),
                         'English':['None' if i==2 else 'word'+str(i+1) for i in range(len(words))]})
        occ=qf[['Surah','Ayah','Word']].copy();occ['Segment']=1;occ['Vocabulary ID']=['v'+str(i) for i in range(len(words))]
        occ['Arabic']=words
        return qm,qf,occ

    def test_all_annotations_retained_and_english_word_order_exact(self):
        source='۞ أَلِفٌ ۙ بَاءٌ ۛ جِيمٌ ۜ دَالٌ ۩ ۛ هَاءٌ ۖ وَاوٌ ۚ'
        words=['أَلِفٌ','بَاءٌ','جِيمٌ','دَالٌ','هَاءٌ','وَاوٌ']
        qm,qf,occ=self.tables(words)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'tanzil.txt';path.write_text('1|1|'+source)
            enriched,context=build_context(occ,qm,qf,path)
        unique=context.drop_duplicates(['Context Source Start','Context Source End']).sort_values('Context Source Start')
        reconstructed=''.join(r['Context Before Arabic']+r['Context Target Arabic']+r['Context After Arabic'] for _,r in unique.iterrows())
        self.assertEqual(reconstructed,source)
        self.assertEqual(context['Waqf Word Count'].tolist(),[5,5,5,5,5,1])
        self.assertEqual(context.iloc[2]['Context Word Glosses'],['word1','word2','None','word4','word5'])
        self.assertIn('None',context.iloc[2]['Context English'])
        for _,record in context.iterrows():
            self.assertEqual(record['Context Before Arabic']+record['Context Target Arabic']+record['Context After Arabic'],
                             source[record['Context Source Start']:record['Context Source End']])
        self.assertEqual(enriched.Arabic.tolist(),words)
        self.assertTrue(context['Context Semantic Review Required'].all())

    def test_attached_marks_and_explicit_merges_preserve_source(self):
        text='أَلِفٌۙ بَاءٌۖ جِيمٌ۩'
        words,bounds,offsets,start=tokenize_display(1,1,text)
        self.assertEqual([w.lexical for w in words],['أَلِفٌ','بَاءٌ','جِيمٌ'])
        self.assertEqual(sorted(bounds),[2,3])
        self.assertEqual(text[words[1].end:offsets[2]],'ۖ')
        for s,a,source in [(2,181,'أَلِفٌ بَعْدَ مَا بَاءٌ'),(8,6,'بَعْدَ مَا'),(13,37,'بَعْدَ مَا'),(37,130,'إِلْ يَاسِينَ')]:
            spans,_,_,_=tokenize_display(s,a,source)
            self.assertIn(' ',spans[-1].lexical if len(spans)==1 else spans[1].lexical)
        with self.assertRaises(ValueError):tokenize_display(2,181,'بَعْدَ ۘ مَا')

    def test_unexpected_basmala_or_interior_stop_fails(self):
        with self.assertRaises(ValueError):tokenize_display(2,1,'أَلِفٌ بَاءٌ جِيمٌ دَالٌ هَاءٌ')
        with self.assertRaises(ValueError):tokenize_display(1,1,'كَۚتَبَ')
        spans,_,_,start=tokenize_display(2,1,'بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ أَلِفٌ')
        self.assertEqual(len(spans),1);self.assertGreater(start,0)

    def test_duplicate_or_missing_gloss_rejected_before_dedup(self):
        qm,qf,occ=self.tables(['أَلِفٌ'])
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'text';path.write_text('1|1|أَلِفٌ')
            bad=pd.concat([qf,qf.assign(English='different')])
            with self.assertRaises(ValueError):build_context(occ,qm,bad,path)
            qf.loc[0,'English']=None
            with self.assertRaises(ValueError):build_context(occ,qm,qf,path)

    def test_initial_shadda_key_nfc_nfd_and_internal_gemination(self):
        import unicodedata
        assimilated='مُّقَرَّب';plain='مُقَرَّب'
        self.assertEqual(vocalized_compare_key(assimilated),vocalized_compare_key(plain))
        self.assertEqual(vocalized_compare_key(unicodedata.normalize('NFD',assimilated)),vocalized_compare_key(plain))
        self.assertNotEqual(vocalized_compare_key('مُقَرَّب'),vocalized_compare_key('مُقَرَب'))
        self.assertEqual(assimilated,'مُّقَرَّب')

    def test_exact_html_round_trip_preserves_spacing_and_annotations(self):
        from quran_vocab.context.render import context_html
        import re
        row={'Context Before Arabic':'۞  أَلِفٌ ۙ ', 'Context Target Arabic':'بَاءٌ', 'Context After Arabic':' ۜ <&> ۩'}
        rendered=context_html(row)
        visible=html.unescape(re.sub(r'</?span[^>]*>','',rendered))
        self.assertEqual(visible,''.join(row.values()))
        self.assertIn('&lt;&amp;&gt;',rendered)
