"""Actual Anki full-package import/queue/render smoke in a new disposable directory."""
import argparse,html,json,sys,unicodedata
from pathlib import Path
import hashlib
sys.path.insert(0,'/Applications/Anki.app/Contents/Resources/app_packages')
from anki.collection import Collection
from anki import import_export_pb2 as ie


def run(package_dir,output):
    output.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((package_dir/'manifest.json').read_text())
    c=Collection(str(output/'disposable.anki2'))
    try:
        for attempt in range(2):
            c.import_anki_package(ie.ImportAnkiPackageRequest(package_path=str(package_dir/'review-candidate.apkg'),
                options=ie.ImportAnkiPackageOptions(update_notes=1,update_notetypes=1,with_scheduling=False,with_deck_configs=False)))
            assert c.db.scalar('select count(*) from notes')==manifest['notes']
            assert c.db.scalar('select count(*) from cards')==manifest['notes']
        expected={note['guid']:note for note in manifest['semantic_notes']}
        for nid,guid,fields,tags in c.db.all('select id,guid,flds,tags from notes'):
            # Anki canonicalizes field text to NFC during import. Preserve all other content.
            assert fields.split('\x1f')==[unicodedata.normalize('NFC', value) for value in expected[guid]['fields']]
            assert set(tags.split())==set(expected[guid]['tags'])
        c.decks.select(c.db.scalar('select did from cards limit 1'))
        queue=c.sched.get_queued_cards(fetch_limit=5)
        ranks=[int(c.get_card(card.card.id).note()['FrequencyRank']) for card in queue.cards]
        assert ranks==sorted(ranks) and len(ranks)==5
        ordered=sorted(manifest['semantic_notes'],key=lambda row:row['frequency_rank'])
        choices=[ordered[0],max(ordered,key=lambda row:len(row['fields'][8]))]
        special=next((row for row in ordered if any(mark in row['fields'][8] for mark in 'ۛۜ۩')),ordered[-1]);choices.append(special)
        for i,entry in enumerate(choices):
            nid=c.db.scalar('select id from notes where guid=?',entry['guid']);card=c.get_card(c.db.scalar('select id from cards where nid=?',nid))
            body=card.answer()
            assert 'Experimental review candidate' in body and '{{' not in body
            css=card.note().note_type()['css']
            page='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style></head><body class="card">'+body+'</body></html>'
            (output/f'preview-{i}.html').write_text(page)
        assert c.db.scalar('pragma integrity_check')=='ok'
        report={'package_manifest_sha256':hashlib.sha256((package_dir/'manifest.json').read_bytes()).hexdigest(),'verdict':'PASS','backend':'Anki26.9.4','notes':manifest['notes'],'repeat_imports':2,
                'fields_tags_guids':'PASS (Anki NFC normalization)' ,'initial_queue_ranks':ranks,'preview_html_count':3,
                'production_collection_touched':False,'mobile_client_certified':False}
        (output/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    finally:c.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('package',type=Path);p.add_argument('output',type=Path);args=p.parse_args();run(args.package.resolve(),args.output.resolve())
