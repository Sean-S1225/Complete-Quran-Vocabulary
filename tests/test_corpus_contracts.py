import unittest
import pandas as pd
from quran_vocab.corpus.build import validate_coordinates, read_qf
from quran_vocab.reports.frequency import frequency_report, validate_aggregation

class CorpusContracts(unittest.TestCase):
    def test_duplicate_null_fractional_keys_rejected(self):
        for values in [[1,1],[1,None],[1,1.5]]:
            frame=pd.DataFrame({'Surah':values,'Ayah':[1,1],'Word':[1,1]})
            with self.assertRaises(ValueError):validate_coordinates(frame,['Surah','Ayah','Word'],'fixture')

    def test_stable_frequency_under_shuffle(self):
        frame=pd.DataFrame({'Vocabulary ID':['b','a','b','a','c']})
        a=frequency_report(frame);b=frequency_report(frame.sample(frac=1,random_state=9))
        pd.testing.assert_frame_equal(a,b)
        self.assertEqual(a['Vocabulary ID'].tolist(),['a','b','c'])
        self.assertEqual(a.Frequency.sum(),len(frame))

    def test_conflicting_aggregation(self):
        frame=pd.DataFrame({'Vocabulary ID':['a','a'],'Root':['x','y'],'Morphology':['STEM','STEM']})
        with self.assertRaises(ValueError):validate_aggregation(frame)

if __name__=='__main__':unittest.main()

class TextParsingContracts(unittest.TestCase):
    def test_literal_none_is_not_null(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'qf.csv'
            path.write_text('Surah,Ayah,Word,English,Audio,Juz,Hizb,Rub el Hizb\n1,1,1,None,wbw/test.mp3,1,1,1\n')
            self.assertEqual(read_qf(path).English.iloc[0],'None')
            self.assertTrue(pd.isna(read_qf(path,legacy_na=True).English.iloc[0]))

class MigrationSummaryContracts(unittest.TestCase):
    def test_merge_survivor_also_requires_review(self):
        from quran_vocab.pipeline import summarize_identity
        mapping=pd.DataFrame({'Old Vocabulary ID':['a','b','c'],
                              'New Vocabulary ID':['a','a',''],
                              'Disposition':['retain','alias','exclude-bound']})
        result=summarize_identity(mapping).set_index('Old Vocabulary ID')
        self.assertEqual(result.loc['a','Disposition'],'population_changed')
        self.assertTrue(result.loc['a','Requires Identity Review'])
        self.assertEqual(result.loc['a','New Canonical Occurrences'],2)
        self.assertEqual(result.loc['c','Disposition'],'retired')

class OptionalFrequencyCli(unittest.TestCase):
    def test_report_from_any_cwd(self):
        import tempfile
        import subprocess
        import sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'occ.csv'
            source.write_text('Vocabulary ID\nb\na\nb\n')
            subprocess.run([sys.executable,'-m','quran_vocab.cli','report','frequency',
                            '--occurrences',str(source),'--output-dir',str(root/'out')],
                           cwd=root,check=True,capture_output=True)
            result=pd.read_csv(root/'out'/'result'/'frequency.csv')
            self.assertEqual(result['Frequency'].tolist(),[2,1])

class StreamedExports(unittest.TestCase):
    def test_nested_csv_preserves_evidence(self):
        import tempfile,json,gzip,csv
        from pathlib import Path
        from quran_vocab.pipeline import write_nested_csv
        frame=pd.DataFrame({'evidence':[[{'word':'ع','gloss':'None'}]],'empty':['']},index=pd.Index(['x'],name='Vocabulary ID'))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'out.csv.gz';write_nested_csv(frame,path,include_index=True)
            with gzip.open(path,'rt',encoding='utf-8',newline='') as stream:row=next(csv.DictReader(stream))
            self.assertEqual(row['Vocabulary ID'],'x')
            self.assertEqual(json.loads(row['evidence']),frame.evidence.iloc[0])
            self.assertEqual(row['empty'],'')
