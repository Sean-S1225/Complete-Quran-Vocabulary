"""Read-only collection snapshots and reviewable three-way update plans; no apply operation."""
import html,json,sqlite3
from pathlib import Path
from .schema import MODEL_ID,MODEL_FIELDS
from .migration import reconcile_fields,reconcile_tags


def snapshot_collection(path):
    path=Path(path).resolve()
    if not path.is_file():raise ValueError('Explicit existing collection required; close Anki before snapshot')
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    try:
        db.execute('begin')
        models=json.loads(db.execute('select models from col').fetchone()[0])
        model=models.get(str(MODEL_ID))
        if not model or [field['name'] for field in model['flds']]!=MODEL_FIELDS:raise ValueError('Collection note schema differs')
        notes=[]
        for nid,guid,fields,tags in db.execute('select id,guid,flds,tags from notes where mid=?',(MODEL_ID,)):
            values=fields.split('\x1f')
            if len(values)!=len(MODEL_FIELDS):raise ValueError('Collection field count differs')
            notes.append({'note_id':nid,'guid':guid,'vocabulary_id':html.unescape(values[0]),
                          'fields':dict(zip(MODEL_FIELDS,values)),'tags':tags.split(),
                          'cards':[list(row) for row in db.execute('select id,type,queue,due,ivl,reps,lapses,odid,odue from cards where nid=?',(nid,))]})
        return {'schema_version':1,'mode':'read-only-snapshot','field_order':MODEL_FIELDS,'notes':notes}
    finally:db.close()


def plan_update(previous,incoming,snapshot):
    if any(doc.get('field_order')!=MODEL_FIELDS for doc in [previous,incoming,snapshot]):raise ValueError('Update schema requires migration')
    old={n['guid']:n for n in previous['semantic_notes']};new={n['guid']:n for n in incoming['semantic_notes']}
    records=[]
    for current in snapshot['notes']:
        guid=current['guid']
        if guid not in old or guid not in new:
            records.append({'guid':guid,'vocabulary_id':current['vocabulary_id'],'action':'retain_unknown_or_retired_note_and_history','apply':False});continue
        baseline=dict(zip(MODEL_FIELDS,old[guid]['fields']));candidate=dict(zip(MODEL_FIELDS,new[guid]['fields']))
        merged,conflicts=reconcile_fields(baseline,current['fields'],candidate)
        records.append({'guid':guid,'vocabulary_id':current['vocabulary_id'],'proposed_fields':merged,
                        'proposed_tags':reconcile_tags(old[guid]['tags'],current['tags'],new[guid]['tags']),
                        'conflicts':conflicts,'scheduling':'unchanged','apply':False})
    return {'schema_version':1,'mode':'plan-only','records':records,'apply_supported':False}
