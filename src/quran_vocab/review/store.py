"""Lossless revision prototype. Legacy review CLIs are not migrated yet."""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile


def revision(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    content = Path(path).read_bytes()
    rows = list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'))))
    ids = [row.get('Vocabulary ID') for row in rows]
    if any(not key for key in ids) or len(set(ids)) != len(ids):
        raise ValueError('Missing or duplicate Vocabulary ID')
    return rows, hashlib.sha256(content).hexdigest()


def save(path, rows, expected_revision):
    """Compare-and-swap under an exclusive lock; retain prior bytes before replace."""
    path = Path(path)
    lock = path.with_name(path.name + '.lock')
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    temporary = None
    try:
        os.close(descriptor)
        old, current = load(path)
        if current != expected_revision:
            raise ValueError('Stale review revision; reload and reconcile')
        ids = [r.get('Vocabulary ID') for r in rows]
        if any(not key for key in ids) or len(ids) != len(set(ids)):
            raise ValueError('Missing or duplicate Vocabulary ID')
        fields = list(old[0]) if old else list(rows[0])
        if any(set(r) != set(fields) for r in rows):
            raise ValueError('Schema change requires explicit migration')
        history = path.with_name(path.name + '.history')
        history.mkdir(mode=0o700, exist_ok=True)
        backup = history / (current + '.csv')
        if not backup.exists():
            backup.write_bytes(path.read_bytes())
            backup.chmod(0o600)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8-sig', newline='', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        return revision(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        lock.unlink()


def migrate_legacy(rows):
    """Pure lossless prototype: blanks remain inherit; never infer suppression."""
    return [{'schema_version': 1, 'legacy': dict(row),
             'fields': {field: {'mode': 'replace' if row.get(field, '') else 'inherit',
                                'value': row.get(field, '')}
                        for field in ('Manual Headword', 'Manual Plural', 'Manual Definition')},
             'approval_provenance': 'legacy-unfingerprinted'} for row in rows]
