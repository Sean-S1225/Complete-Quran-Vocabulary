import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from quran_vocab.finalize.pipeline import load_acceptance_ledger,run_finalize
from quran_vocab.lexicon.selection import POLICY_VERSION

class FinalizeContracts(unittest.TestCase):
    def test_duplicate_or_boolean_acceptance_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'ledger.json'
            for text in ['{"policy_version":"'+POLICY_VERSION+'","decisions":{"x":{},"x":{}}}',
                         json.dumps({'policy_version':POLICY_VERSION,'decisions':{'x':True}}),
                         json.dumps({'policy_version':'stale','decisions':{}})]:
                path.write_text(text)
                with self.assertRaises(ValueError):load_acceptance_ledger(path)
            path.write_text(json.dumps({'policy_version':POLICY_VERSION,'decisions':{}}))
            decisions,fingerprint=load_acceptance_ledger(path)
            self.assertEqual(decisions,{})
            self.assertEqual(len(fingerprint),64)

    def test_bad_parent_hash_rejected_before_pickle_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);parent=root/'evidence';parent.mkdir()
            (parent/'vocabulary_frozen.pkl').write_bytes(b'not a trusted pickle')
            (parent/'complete.json').write_text('{}')
            (parent/'manifest.json').write_text(json.dumps({'profile':'corrected-v1','evidence':True,
                'output_hashes':{'vocabulary_frozen.pkl':'invalid'}}))
            with patch('quran_vocab.finalize.pipeline.pd.read_pickle',side_effect=AssertionError('Unsafe read')) as reader:
                with self.assertRaises(ValueError):run_finalize(root,parent,root/'new-output')
                reader.assert_not_called()
            self.assertFalse((root/'new-output').exists())
