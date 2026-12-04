import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from quran_vocab.artifacts import stage_output
from quran_vocab.review.store import load, save, migrate_legacy

ROOT = Path(__file__).resolve().parents[1]

class FoundationTests(unittest.TestCase):
    def test_decision_history_conflict_and_lossless_migration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'decisions.csv'
            path.write_text('Vocabulary ID,Manual Headword,Manual Plural,Manual Definition,Manual Notes,Reviewed\na,ع,,,"note\nline",True\n', encoding='utf-8-sig')
            original = path.read_bytes()
            rows, rev = load(path)
            migrated = migrate_legacy(rows)
            self.assertEqual(migrated[0]['legacy'], rows[0])
            self.assertEqual(migrated[0]['fields']['Manual Plural']['mode'], 'inherit')
            rows[0]['Manual Definition'] = 'None'
            new = save(path, rows, rev)
            self.assertNotEqual(new, rev)
            self.assertEqual((path.with_name(path.name+'.history') / (rev+'.csv')).read_bytes(), original)
            with self.assertRaises(ValueError): save(path, rows, rev)
            lock = path.with_name(path.name+'.lock'); lock.touch()
            with self.assertRaises(FileExistsError): save(path, rows, new)
            lock.unlink()
            rows.append(dict(rows[0]))
            with self.assertRaises(ValueError): save(path, rows, new)
            self.assertEqual(load(path)[0][0]['Manual Definition'], 'None')

    def test_stage_protection_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                with stage_output(root/'input'/'child', [root/'input']): pass
            with self.assertRaises(RuntimeError):
                with stage_output(root/'failed') as work:
                    (work/'partial').write_text('partial')
                    raise RuntimeError('interruption')
            self.assertFalse((root/'failed').exists())
            with stage_output(root/'good') as work: (work/'data').write_text('ok')
            self.assertTrue((root/'good'/'result'/'complete.json').exists())
            with self.assertRaises(FileExistsError):
                with stage_output(root/'good'): pass

    def test_notebook_clients_never_write_data_or_decisions(self):
        import ast
        for path in ROOT.glob('0[1-4]_*.ipynb'):
            if 'copy' in path.name:continue
            notebook=json.loads(path.read_text())
            for cell in notebook['cells']:
                if cell['cell_type']!='code':continue
                self.assertEqual(cell.get('outputs'),[])
                self.assertIsNone(cell.get('execution_count'))
                tree=ast.parse(''.join(cell['source']))
                self.assertFalse(any(isinstance(n,(ast.FunctionDef,ast.ClassDef)) for n in ast.walk(tree)))
                forbidden={'to_csv','to_pickle','to_parquet','write_text','write_bytes','open','exec','eval'}
                self.assertFalse(any(isinstance(n,ast.Call) and ((isinstance(n.func,ast.Attribute) and n.func.attr in forbidden) or
                    (isinstance(n.func,ast.Name) and n.func.id in forbidden)) for n in ast.walk(tree)))

    def test_cli_import_has_no_cwd_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable,'-m','quran_vocab.cli','stages'], cwd=directory, capture_output=True, text=True, check=True)
            self.assertIn('corpus', json.loads(result.stdout)['stages'])
            self.assertEqual(list(Path(directory).iterdir()), [])

if __name__ == '__main__': unittest.main()
