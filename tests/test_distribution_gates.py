import copy,tempfile,unittest
from pathlib import Path
from quran_vocab.distribution import source_notices,check_rights,SOURCES
from quran_vocab.pipeline import digest

class DistributionGates(unittest.TestCase):
    def test_notice_bytes_retained_without_verse_or_inferred_clearance(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);hashes={}
            for key,(name,_,_) in SOURCES.items():
                notice=b'# Copyright Test\r\n# TERMS: retain verbatim\r\n' if key in {'qac','tanzil'} else b''
                (root/name).write_bytes(notice+b'1|1|DATA NOT A NOTICE\n');hashes[name]=digest(root/name)
            inventory,page=source_notices(root,hashes)
            self.assertFalse(inventory['cleared_for_distribution'])
            self.assertNotIn('DATA NOT A NOTICE',page)
            for record in inventory['sources'][:2]:
                self.assertEqual(record['notice'],'# Copyright Test\r\n# TERMS: retain verbatim\r\n')
            (root/'quran-uthmani.txt').write_text('changed')
            with self.assertRaises(ValueError):source_notices(root,hashes)
            with self.assertRaises(ValueError):source_notices(root,{})

    def test_rights_missing_boolean_stale_or_scope_incomplete_never_pass(self):
        hashes={name:'a'*64 for name,_,_ in SOURCES.values()}
        self.assertTrue(all(v=='UNVERIFIED' for v in check_rights({},hashes).values()))
        self.assertTrue(all(v=='UNVERIFIED' for v in check_rights({'sources':{key:True for key in SOURCES}},hashes).values()))
        records={key:{'snapshot_sha256':hashes[name],'reviewer':'test-human','license_or_grant':'test://grant',
            'attribution_decision':'test://attribution','evidence_refs':['test://evidence'],
            'scopes':{scope:'allowed' for scope in ['acquisition','storage','modification','redistribution']}}
            for key,(name,_,_) in SOURCES.items()}
        self.assertTrue(all(v=='recorded_scope_evidence' for v in check_rights({'sources':records},hashes).values()))
        for change in [lambda r:r.update(snapshot_sha256='b'*64),lambda r:r.update(evidence_refs=[]),
                       lambda r:r['scopes'].update(storage='unknown'),lambda r:r.update(scopes=True)]:
            altered=copy.deepcopy(records);change(altered['qac'])
            self.assertEqual(check_rights({'sources':altered},hashes)['qac'],'UNVERIFIED')
        self.assertEqual(check_rights({'sources':records},hashes,audio_hashes=['c'*64])['audio'],'UNVERIFIED')
