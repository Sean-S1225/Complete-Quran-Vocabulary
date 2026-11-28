"""Private pre-remediation snapshot. No network; never follows directory symlinks."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def snapshot(root, destination):
    root, destination = root.resolve(), destination.resolve()
    if destination == root or root in destination.parents:
        raise ValueError('Snapshot must be outside working tree')
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)
    os.chmod(destination, 0o700)
    records = []
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in {'.git', 'CompleteQuranVocabulary', '__pycache__', '.pytest_cache'} )
        for name in sorted(files):
            source = Path(directory) / name
            relative = source.relative_to(root)
            target = destination / 'files' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_symlink():
                # Audit replay symlinks are preserved as metadata; real root inputs copied separately.
                records.append({'path': str(relative), 'symlink': os.readlink(source)})
                continue
            before = sha(source)
            shutil.copy2(source, target)
            os.chmod(target, 0o600)
            if sha(target) != before or sha(source) != before:
                raise RuntimeError(f'Unstable copy: {relative}')
            records.append({'path': str(relative), 'sha256': before, 'size': source.stat().st_size,
                            'mtime_ns': source.stat().st_mtime_ns})
    with (root / 'manual_lexeme_review.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    report = {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
              'records': records, 'manual_rows': len(rows),
              'reviewed': sum(r['Reviewed'].lower() == 'true' for r in rows)}
    # Independent restored copies exercise both parsed decisions and large frozen evidence.
    with tempfile.TemporaryDirectory(prefix='cqv-restore-') as temporary:
        for name in ['manual_lexeme_review.csv', 'vocabulary_frozen.pkl', 'vocabulary_occurrences_frozen.pkl']:
            restored = Path(temporary) / name
            shutil.copy2(destination / 'files' / name, restored)
            assert sha(restored) == sha(root / name)
        with (Path(temporary) / 'manual_lexeme_review.csv').open(encoding='utf-8-sig', newline='') as stream:
            assert list(csv.DictReader(stream)) == rows
    report['restore_test'] = 'PASS: decisions parsed equality and both frozen pickle byte hashes; no pickle executed'
    (destination / 'manifest.json').write_text(json.dumps(report, indent=2))
    os.chmod(destination / 'manifest.json', 0o600)
    print(json.dumps({'destination': str(destination), 'files': len(records), 'manual_rows': len(rows),
                      'reviewed': report['reviewed'], 'restore_test': 'PASS'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    snapshot(args.root, args.destination)
