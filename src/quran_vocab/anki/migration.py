"""Conservative identity and three-way edit plans. No automatic studied-note deletion/merge."""
import json
import html
import re

GENERATED_TAG_PREFIXES=('Quran::','Source::')
GENERATED_TAGS={'CompleteQuranVocabulary','NeedsReview','Experimental'}


def is_generated_tag(tag):
    return tag in GENERATED_TAGS or tag=='Source::ManualReview' or bool(re.fullmatch(r'Quran::(?:Surah::\d{3}|Juz::\d{2}|Hizb::\d{3}|Rub::\d{3})',tag))


def reconcile_fields(previous,local,incoming):
    if set(previous)!=set(local) or set(previous)!=set(incoming):raise ValueError('Schema migration requires separate adjudication')
    if 'VocabularyID' in previous and (local['VocabularyID']!=previous['VocabularyID'] or incoming['VocabularyID']!=previous['VocabularyID']):
        raise ValueError('Identity edits require explicit migration')
    merged={};conflicts={};handled=set()
    groups={'occurrence':{'QuranicForm','OccurrenceGloss','ExampleReference','Audio'},
            'lexical':{'Headword','Plural','Definition','Root','POS','HeadwordSource','DefinitionSource'},
            'frequency':{'Frequency','FrequencyRank'}}
    for group,fields in groups.items():
        fields=fields & set(previous)
        if not fields:continue
        old={k:previous[k] for k in fields};ours={k:local[k] for k in fields};new={k:incoming[k] for k in fields}
        if ours==old:merged.update(new)
        elif new==old or ours==new:merged.update(ours)
        else:
            merged.update(ours)
            conflicts.update({k:{'previous':old[k],'local':ours[k],'incoming':new[k],'coupled_group':group} for k in fields})
        handled.update(fields)
    for key in set(previous)-handled:
        old,ours,new=previous[key],local[key],incoming[key]
        if ours==old:merged[key]=new
        elif new==old or new==ours:merged[key]=ours
        else:merged[key]=ours;conflicts[key]={'previous':old,'local':ours,'incoming':new}
    return merged,conflicts


def reconcile_tags(previous,local,incoming):
    previous,local,incoming=map(set,[previous,local,incoming])
    additions=local-previous  # Preserve local additions irrespective of their prefix.
    user={tag for tag in local if not is_generated_tag(tag)}
    removed={tag for tag in previous-local if not is_generated_tag(tag)}
    return sorted(additions | user | {tag for tag in incoming if is_generated_tag(tag)} |
                  {tag for tag in incoming if not is_generated_tag(tag) and tag not in removed})


def identity_plan(migration_rows):
    records=[]
    for row in migration_rows:
        disposition=row['Disposition'];targets=json.loads(row['New Vocabulary IDs']) if isinstance(row['New Vocabulary IDs'],str) else row['New Vocabulary IDs']
        if disposition=='unchanged':action='retain_same_guid'
        elif disposition=='population_changed':action='retain_guid_reconfirm_content'
        else:action='retain_old_note_and_history_pending_adjudication'
        records.append({'old_id':row['Old Vocabulary ID'],'targets':targets,'disposition':disposition,'action':action,
            'delete_old_note':False,'merge_scheduling':False,'inherit_approval':False if disposition!='unchanged' else 'field-fingerprint-policy',
            'reversible':True})
    return {'schema_version':1,'mode':'plan-only','records':records,'apply_supported':False}


def reposition_new(collection,ranks,backup_folder):
    """Explicit adapter for an already-open collection; real backup first, new-only backend operation."""
    from pathlib import Path
    from .schema import MODEL_ID
    if any(type(rank) is not int or rank<1 for rank in ranks.values()) or len(set(ranks.values()))!=len(ranks):
        raise ValueError('Ranks must be unique positive integers')
    backup_folder=Path(backup_folder).resolve();backup_folder.mkdir(parents=True,exist_ok=True)
    if not collection.create_backup(backup_folder=str(backup_folder),force=True,wait_for_completion=True):
        raise ValueError('Collection backup did not complete')
    if not list(backup_folder.iterdir()):raise ValueError('No collection backup artifact produced')
    eligible=[];before={}
    for cid,nid,kind,queue,odid in collection.db.all('select id,nid,type,queue,odid from cards'):
        card=collection.get_card(cid);note=card.note()
        if note.mid!=MODEL_ID:continue
        key=html.unescape(note['VocabularyID'])
        before[cid]=(card.type,card.queue,card.due,card.ivl,card.reps,card.lapses,card.odid,card.odue)
        if key in ranks and kind==0 and queue==0 and odid==0 and card.reps==0 and collection.db.scalar('select count(*) from revlog where cid=?',cid)==0:
            eligible.append((int(ranks[key]),key,cid))
    eligible.sort();ids=[cid for _,_,cid in eligible]
    if ids:collection.sched.reposition_new_cards(card_ids=ids,starting_from=1,step_size=1,randomize=False,shift_existing=False)
    changed=set(ids)
    for cid,state in before.items():
        card=collection.get_card(cid);after=(card.type,card.queue,card.due,card.ivl,card.reps,card.lapses,card.odid,card.odue)
        if cid not in changed and after!=state:raise RuntimeError('Non-new scheduling changed; restore backup')
        if cid in changed and (after[:2]!=state[:2] or after[3:]!=state[3:]):raise RuntimeError('Unexpected new-card state change; restore backup')
    return {'repositioned':ids,'backup_folder':str(backup_folder),'identity_history_changes':False}
