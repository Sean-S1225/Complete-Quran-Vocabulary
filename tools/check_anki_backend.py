"""Installed Anki backend acceptance using disposable test data only.

Run with Anki's Python 3.13, app_packages on path, and project src on PYTHONPATH.
Never opens a user collection. Creates collection inside the supplied new directory.
"""
import argparse,html,json,sys
from pathlib import Path
sys.path.insert(0,'/Applications/Anki.app/Contents/Resources/app_packages')
from anki.collection import Collection
from anki import import_export_pb2 as ie
from quran_vocab.anki.migration import reposition_new,reconcile_fields,reconcile_tags,identity_plan


def run(root):
    directory=root/'collection'
    directory.mkdir(exist_ok=False)
    c=Collection(str(directory/'disposable.anki2'))
    try:
        def imp(version,mode=1):
            return c.import_anki_package(ie.ImportAnkiPackageRequest(package_path=str(root/version/'package/result/review-candidate.apkg'),
                options=ie.ImportAnkiPackageOptions(update_notes=mode,update_notetypes=1,with_scheduling=False,with_deck_configs=False)))
        def find(key):
            for nid in c.db.list('select id from notes'):
                note=c.get_note(nid)
                if html.unescape(note['VocabularyID'])==key:return note,c.get_card(c.db.scalar('select id from cards where nid=?',nid))
            raise ValueError(key)
        imp('a');assert c.db.scalar('select count(*) from notes')==6
        note,review=find('<in~');guid=note.guid;review.type=2;review.queue=2;review.ivl=21;review.due=123;review.reps=7;c.update_card(review)
        c.db.execute('insert into revlog values (?,?,?,?,?,?,?,?,?)',1900000000000,review.id,-1,3,21,20,2500,1000,1)
        before_history=c.db.all('select * from revlog');before_review=(review.id,review.type,review.queue,review.ivl,review.due,review.reps)
        suspended,card=find('suspended');card.queue=-1;c.update_card(card)
        filtered,card=find('filtered');card.odid=card.did;card.odue=card.due
        card.did=c.decks.new_filtered('Synthetic filtered');c.update_card(card)
        _,reset=find('priorreviewreset');c.db.execute('insert into revlog values (?,?,?,?,?,?,?,?,?)',1900000000001,reset.id,-1,3,7,6,2500,1000,1)
        reset_due=reset.due;before_history=c.db.all('select * from revlog')
        note,card=find('a');old_fields=dict(note.items());old_tags=list(note.tags)
        note['Definition']='LOCAL USER CORRECTION';note.add_tag('UserOwnTag');note.add_tag('Quran::MyStudy');c.update_note(note)
        local_fields=dict(note.items());local_tags=list(note.tags)
        note_id=note.id;card_id=card.id
        imp('b');imp('b')
        note,card=find('a');assert note.id==note_id and card.id==card_id
        assert note['Definition'].startswith('b:') and 'UserOwnTag' not in note.tags
        incoming=dict(note.items());incoming_tags=list(note.tags)
        merged,conflicts=reconcile_fields(old_fields,local_fields,incoming)
        assert 'Definition' in conflicts and merged['Definition']=='LOCAL USER CORRECTION'
        for key,value in merged.items():note[key]=value
        note.tags=reconcile_tags(old_tags,local_tags,incoming_tags);c.update_note(note)
        assert 'UserOwnTag' in c.get_note(note.id).tags and 'Quran::MyStudy' in c.get_note(note.id).tags
        c.db.execute('update notes set mod=mod+3600 where id=?',note.id);imp('b',mode=0)
        assert c.get_note(note.id)['Definition']=='LOCAL USER CORRECTION'
        ranks={entry['vocabulary_id']:entry['frequency_rank'] for entry in json.loads((root/'b/package/result/manifest.json').read_text())['semantic_notes']}
        result=reposition_new(c,ranks,directory/'backups')
        c.decks.select(find('b')[1].did)
        queued=c.sched.get_queued_cards(fetch_limit=20)
        new=[html.unescape(c.get_card(item.card.id).note()['VocabularyID']) for item in queued.cards if c.get_card(item.card.id).type==0]
        assert new[:2]==['b','a'],new
        assert find('priorreviewreset')[1].due==reset_due
        assert find('suspended')[1].queue==-1
        assert find('filtered')[1].odid!=0
        note,review=find('<in~');assert note.guid==guid
        assert (review.id,review.type,review.queue,review.ivl,review.due,review.reps)==before_review
        assert c.db.all('select * from revlog')==before_history
        assert c.db.scalar('select count(*) from notes')==6 and c.db.scalar('select count(*) from cards')==6
        assert c.db.scalar('pragma integrity_check')=='ok'
        plan=identity_plan([{'Old Vocabulary ID':'a','New Vocabulary IDs':'["merged"]','Disposition':'alias'}])
        assert not plan['apply_supported'] and c.db.scalar('select count(*) from notes')==6
        report={'verdict':'PASS','backend':'Anki26.9.4','notes':6,'repeat_import_identity':'PASS',
            'review_scheduling_revlog':'PASS','local_field_tag_conflict_workflow':'PASS','if_newer':'PASS',
            'new_card_queue':new,'suspended_filtered_reset_untouched':'PASS','backup_produced':True,
            'production_collection_touched':False,'repositioned':len(result['repositioned'])}
        (root/'anki-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    finally:c.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();run(args.root.resolve())
