import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from quran_vocab.workflow import build
from quran_vocab.manifests import write_json
from quran_vocab.pipeline import digest

class WorkflowResume(unittest.TestCase):
    def test_failed_stage_resume_and_changed_review_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'input';root.mkdir();out=Path(directory)/'build'
            for name in ['quranic-corpus-morphology-0.4.txt','QF_Database.csv','quran-morph.csv','kaikki.org-dictionary-Arabic.jsonl','quran-uthmani.txt','manual_lexeme_review.csv']:
                (root/name).write_text('protected fixture')
            calls=[]
            def make(path,profile,**metadata):
                result=path/'result';result.mkdir(parents=True)
                write_json(result/'manifest.json',{'profile':profile,'output_hashes':{},**metadata})
                write_json(result/'complete.json',{'status':'complete'})
            def evidence(*args,**kwargs):calls.append('evidence');make(out/'evidence','corrected-v1')
            def finalize(*args,**kwargs):calls.append('finalize');make(out/'finalized','review-candidates-v1',upstream_manifest_sha256=digest(out/'evidence/result/manifest.json'))
            attempts=[]
            def media(*args,**kwargs):
                attempts.append(1)
                if len(attempts)==1:raise RuntimeError('synthetic cutoff')
                make(out/'media','realized-v1',finalize_manifest_sha256=digest(out/'finalized/result/manifest.json'))
            def package(*args,**kwargs):make(out/'package','package-v1',media_manifest_sha256=digest(out/'media/result/manifest.json'),notes=1)
            with patch('quran_vocab.workflow.run_cached',evidence),patch('quran_vocab.workflow.run_finalize',finalize),patch('quran_vocab.workflow.run_media',media),patch('quran_vocab.workflow.run_package',package):
                with self.assertRaises(RuntimeError):build(root,out,Path(directory)/'cache')
                self.assertFalse((out/'complete.json').exists());self.assertTrue((out/'state.json').exists())
                result=build(root,out,Path(directory)/'cache',resume=True)
                self.assertEqual(calls,['evidence','finalize']);self.assertEqual(result['notes'],1)
                (root/'manual_lexeme_review.csv').write_text('changed')
                with self.assertRaises(ValueError):build(root,out,Path(directory)/'cache',resume=True)
