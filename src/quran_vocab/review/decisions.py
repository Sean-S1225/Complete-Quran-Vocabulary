"""Versioned field review, lossless legacy migration and evidence-scoped expiry.

A decision is a human assertion, never a semantic certificate from this module.
Full-card approval is deliberately separate from lexical-field acceptance.
"""
import copy
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from ..lexicon.selection import stable_hash, manual_issues, blank
from ..manifests import primitive

POLICY = 'field-review-v1'
FIELDS = {'headword': ('Headword', 'Manual Headword'),
          'plural': ('Plural', 'Manual Plural'), 'definition': ('Definition', 'Manual Definition')}


def parse_json(content):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError('Duplicate JSON key: '+key)
            result[key] = value
        return result
    return json.loads(content.decode('utf-8-sig'), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def strict_json(path):
    return parse_json(Path(path).read_bytes())


def fingerprint(vocabulary_id, row, field, mode):
    if field not in FIELDS or mode not in {'inherit', 'replace', 'suppress'}:
        raise ValueError('Unknown field or mode')
    # Rank, tags, display templates and global runtime hashes are not lexical evidence.
    evidence = {'policy': POLICY, 'id': vocabulary_id, 'field': field,
                'morphology': row.get('Morphology Signature', {}),
                'occurrences': row.get('Raw Word Gloss Evidence', []),
                'candidates': row.get('Dictionary Candidate Evidence', []),
                'lexical_policy': row.get('Lexical Policy Version', '')}
    if mode == 'inherit': evidence['value'] = row.get(FIELDS[field][0], '')
    return stable_hash(primitive(evidence))


def content_issues(decision, field, value):
    issues = manual_issues(FIELDS[field][1], value)
    # A repeated base letter is a risk signal, not proof of an incorrect word.
    # A human may resolve that single warning with specific supporting evidence.
    adjudication = decision.get('integrity_adjudication', {})
    if not isinstance(adjudication, dict): raise ValueError('Invalid integrity adjudication')
    refs = adjudication.get('suspicious_terminal_base_repeat', [])
    if isinstance(refs, list) and refs and all(isinstance(r, str) and r.strip() for r in refs):
        issues = [issue for issue in issues if issue != 'suspicious_terminal_base_repeat']
    return issues


def validate_decision(decision, field):
    required = {'mode', 'value', 'evidence_fingerprint', 'reviewer', 'reviewed_at', 'evidence_refs'}
    if not isinstance(decision, dict) or not required <= set(decision):
        raise ValueError('Incomplete attributed field decision')
    if decision['mode'] not in {'inherit', 'replace', 'suppress'}: raise ValueError('Unknown mode')
    if not isinstance(decision['value'], str): raise ValueError('Field value must be text')
    if decision['mode'] != 'replace' and decision['value'] != '': raise ValueError('Only replacement carries a value')
    if field != 'plural' and decision['mode'] == 'suppress': raise ValueError('Required lexical field cannot be suppressed')
    if decision['mode'] == 'replace':
        if blank(decision['value']) or content_issues(decision, field, decision['value']):
            raise ValueError('Replacement requires valid content; resolve quarantine before accepting')
    if not isinstance(decision['reviewer'], str) or not decision['reviewer'].strip(): raise ValueError('Reviewer required')
    try:
        date = datetime.fromisoformat(decision['reviewed_at'].replace('Z', '+00:00'))
        if date.tzinfo is None: raise ValueError('Timezone required')
    except (AttributeError, TypeError, ValueError) as error: raise ValueError('Invalid review timestamp') from error
    refs = decision['evidence_refs']
    if not isinstance(refs, list) or not refs or any(not isinstance(r, str) or not r.strip() for r in refs):
        raise ValueError('Nonempty evidence references required')
    digest = decision['evidence_fingerprint']
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('Evidence SHA256 required')


def validate_store(store):
    if not isinstance(store, dict) or store.get('schema_version') != 2 or store.get('policy_version') != POLICY:
        raise ValueError('Unsupported review store')
    for name in ['records', 'legacy_archive', 'identity_map']:
        if not isinstance(store.get(name), dict): raise ValueError('Missing store object: '+name)
    for key, record in store['records'].items():
        if not key or not isinstance(record, dict) or not isinstance(record.get('fields'), dict):
            raise ValueError('Invalid review record')
        for field, decision in record['fields'].items():
            if field not in FIELDS: raise ValueError('Unknown review field')
            validate_decision(decision, field)
    return store


def new_store(legacy_rows, migration, current_ids):
    """Keep every old row exactly once, including retired and merged identities."""
    archive = {}
    for row in legacy_rows:
        key = row.get('Vocabulary ID')
        if not key or key in archive: raise ValueError('Duplicate/missing legacy ID')
        archive[key] = dict(row)
    mapping = {}
    for row in migration:
        old = row['Old Vocabulary ID']
        if old in mapping: raise ValueError('Duplicate identity migration')
        targets = json.loads(row['New Vocabulary IDs'])
        if not isinstance(targets, list) or not set(targets) <= set(current_ids): raise ValueError('Invalid identity target')
        mapping[old] = {'targets': targets, 'disposition': row['Disposition'],
                        'requires_identity_review': str(row['Requires Identity Review']).lower() == 'true'}
    if set(archive) - set(mapping): raise ValueError('Legacy identity missing from migration')
    return {'schema_version': 2, 'policy_version': POLICY, 'legacy_archive': archive,
            'identity_map': mapping, 'records': {key: {'fields': {}} for key in sorted(current_ids)}}


def decision_state(store, key, row, field):
    decision = store['records'].get(key, {}).get('fields', {}).get(field)
    if decision is None: return 'unreviewed'
    validate_decision(decision, field)
    if decision['evidence_fingerprint'] != fingerprint(key, row, field, decision['mode']): return 'stale_evidence'
    value = decision['value'] if decision['mode'] == 'replace' else ('' if decision['mode'] == 'suppress' else row.get(FIELDS[field][0], ''))
    if (blank(value) and decision['mode'] != 'suppress') or content_issues(decision, field, value): return 'integrity_failure'
    return 'accepted'


def apply_decisions(final, store):
    validate_store(store)
    if set(store['records']) != set(final.index): raise ValueError('Review identity set changed; explicit migration required')
    result = final.copy(deep=True)
    for key, row in final.iterrows():
        statuses = dict(row.get('Lexical Field Status', {}))
        states = {field: decision_state(store, key, row, field) for field in FIELDS}
        for field, state in states.items():
            if state != 'accepted': continue
            decision = store['records'][key]['fields'][field];column = FIELDS[field][0]
            value = decision['value'] if decision['mode'] == 'replace' else ('' if decision['mode'] == 'suppress' else row[column])
            result.at[key, column] = value
            result.at[key, column+' Source'] = 'Evidence-bound human '+('explicit absence' if decision['mode'] == 'suppress' else 'field review')
            statuses[field] = 'accepted_absent' if decision['mode'] == 'suppress' else 'accepted'
        result.at[key, 'Lexical Field Status'] = statuses
        # Context, audio and source rights do not acquire approval from lexical review.
        result.at[key, 'Reviewed'] = False
        result.at[key, 'Auto QA Flag'] = True
        result.at[key, 'Release Ready'] = False
        reasons = list(row.get('Review Reasons', []))
        reasons += ['field_review:'+field+':'+state for field, state in states.items() if state != 'accepted']
        result.at[key, 'Review Reasons'] = list(dict.fromkeys(reasons))
    return result


def load_store(path):
    path = Path(path)
    content = path.read_bytes()
    return validate_store(parse_json(content)), __import__('hashlib').sha256(content).hexdigest()


def save_store(path, store, expected_revision):
    """CAS under exclusive lock; immutable old bytes retained before atomic replace."""
    validate_store(store);path = Path(path);lock = path.with_name(path.name+'.lock')
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600);os.close(descriptor)
    temporary = None
    try:
        old, actual = load_store(path)
        if actual != expected_revision: raise ValueError('Stale review revision; reload and reconcile')
        # Ordinary review writes cannot delete legacy rows, decisions, or tombstones.
        if store['legacy_archive'] != old['legacy_archive'] or store['identity_map'] != old['identity_map'] or set(store['records']) != set(old['records']):
            raise ValueError('Identity/archive change requires explicit migration')
        if any(set(record['fields']) - set(store['records'][key]['fields']) for key, record in old['records'].items()):
            raise ValueError('Do not delete decisions; replace explicitly and retain history')
        history = path.with_name(path.name+'.history');history.mkdir(mode=0o700, exist_ok=True)
        backup = history/(actual+'.json')
        if backup.exists() and __import__('hashlib').sha256(backup.read_bytes()).hexdigest() != actual:
            raise ValueError('Corrupt review history; preserve current store and recover explicitly')
        if not backup.exists():
            with backup.open('xb') as stream: stream.write(path.read_bytes());stream.flush();os.fsync(stream.fileno())
            backup.chmod(0o600)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(primitive(store), stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            stream.flush();os.fsync(stream.fileno())
        os.replace(temporary, path)
        return load_store(path)[1]
    finally:
        if temporary: temporary.unlink(missing_ok=True)
        lock.unlink()


def record_proposal(store, candidates, proposal):
    """Explicit single-field operation; no inferred approval from CSV Reviewed."""
    key, field = proposal['vocabulary_id'], proposal['field']
    if key not in candidates.index or key not in store['records'] or field not in FIELDS: raise ValueError('Unknown current identity/field')
    decision = proposal['decision'];validate_decision(decision, field)
    if decision_state({'records': {key: {'fields': {field: decision}}}}, key, candidates.loc[key], field) != 'accepted':
        raise ValueError('Stale or invalid field decision')
    updated = copy.deepcopy(store);updated['records'][key]['fields'][field] = copy.deepcopy(decision)
    return updated
