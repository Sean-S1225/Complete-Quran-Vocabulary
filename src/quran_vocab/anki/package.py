"""Offline, manifest-driven package export with unchanged note identity and schema."""
import json
from pathlib import Path
import shutil,sqlite3,tempfile,zipfile
import pandas as pd
from .legacy import MODEL_FIELDS,MODEL_ID,DECK_ID,DECK_NAME,GUID_NAMESPACE,anki_text,make_anki_model
from ..artifacts import stage_output
from ..pipeline import digest
from ..manifests import load_stage,write_json,runtime_stamp
from ..media.validated import validate_audio


def make_model(*,experimental=True):
    model=make_anki_model()
    warning='<div class="status" role="note">Experimental review candidate — lexical/context/audio acceptance may be unresolved.</div>' if experimental else ''
    model.templates[0]['qfmt']=warning+'<div class="label">Citation preview</div>'+model.templates[0]['qfmt']
    model.templates[0]['afmt']=warning+model.templates[0]['afmt'].replace("Qur'an {{ExampleReference}}","Qur'an {{ExampleReference}}")
    model.templates[0]['afmt']=model.templates[0]['afmt'].replace('{{Audio}}','{{#Audio}}<div class="label">Highlighted orthographic-word audio (not the citation headword)</div>{{Audio}}{{/Audio}}{{^Audio}}<div class="label">Word audio omitted: listening verification pending.</div>{{/Audio}}')
    model.templates[0]['afmt']=model.templates[0]['afmt'].replace('{{OccurrenceGloss}}','<div class="label">Rough word-by-word support</div>{{OccurrenceGloss}}')
    model.templates[0]['afmt'] += '<div class="label">{{HeadwordSource}} · {{DefinitionSource}}</div>{{^Definition}}<div class="status">Lexical definition unresolved — review required.</div>{{/Definition}}'
    for side in ['qfmt','afmt']:
        for cls in ['headword arabic','plural arabic','occurrence-arabic arabic']:
            model.templates[0][side]=model.templates[0][side].replace('class="'+cls+'"','lang="ar" class="'+cls+'"')
    model.css+='\n.arabic { overflow-wrap:anywhere; } .status { font-size:14px; padding:10px; border:1px solid currentColor; }\n.nightMode.card, .night_mode.card { color:#eee; background:#202124; } .nightMode .context-target { color:#ffb199; }\n'
    # Browser sort field is metadata; new-card order is assigned due and tested separately.
    model.sort_field_index=7
    return model


def fields_for(vocabulary_id,row,realized):
    record=realized['record'];audio=realized.get('media_filename')
    return [anki_text(vocabulary_id),anki_text(row.Headword),anki_text(row.Plural),anki_text(row.Definition),
        anki_text(row.Root),anki_text(row.POS),anki_text(row.Frequency),anki_text(row['Frequency Rank']),
        record['Context HTML'],anki_text(record['Context English']),anki_text(record['Example Reference']),
        f'[sound:{audio}]' if audio else '',anki_text(row['Observed Forms']),anki_text(row['Headword Source']),
        anki_text(row['Definition Source']),str(bool(row['Auto QA Flag']))]


def run_package(finalized,media,output,*,experimental=False,subset=None,source_root=None):
    import genanki
    finalized,media,output=map(lambda p:Path(p).resolve(),[finalized,media,output])
    stamp=runtime_stamp()
    fm,fh=load_stage(finalized,'review-candidates-v1',required=['review_candidates.pkl']);mm,mh=load_stage(media,'realized-v1',required=['realized.json'])
    if mm['finalize_manifest_sha256']!=fh:raise ValueError('Realized/finalized manifest mismatch')
    if not experimental:
        raise ValueError('Public/trusted release is disabled until linguistic, audio, rights and render gates have evidence')
    final=pd.read_pickle(finalized/'review_candidates.pkl')
    notes=json.loads((media/'realized.json').read_text())['notes']
    if set(notes)!=set(final.index):raise ValueError('Realized identity set mismatch')
    if subset is not None:
        if subset<1:raise ValueError('Subset must be positive')
        final=final.sort_values('Frequency Rank').head(subset)
    from ..distribution import source_notices
    notice_inventory,notice_html=source_notices(source_root,fm.get('source_hashes',{}))
    with stage_output(output,[*list(finalized.iterdir()),*list(media.iterdir())]+([Path(source_root)/record['input_name'] for record in notice_inventory['sources'] if 'input_name' in record] if source_root else [])) as work:
        model=make_model(experimental=True);deck=genanki.Deck(DECK_ID,DECK_NAME)
        deck.description='Experimental review candidate; not a validated learning deck. '+notice_html
        write_json(work/'source-inventory.json',notice_inventory)
        (work/'source-notices.html').write_text(notice_html,encoding='utf-8')
        media_files=[];expected=[];media_hashes={}
        for key,row in final.sort_values('Frequency Rank').iterrows():
            realized=notes[key]
            filename=realized.get('media_filename')
            if filename:
                path=Path(realized['cache_path']);metadata=validate_audio(path)
                if metadata['sha256']!=realized['audio_sha256'] or filename!=metadata['sha256']+'.mp3' or realized['audio_status']!='listened_match':
                    raise ValueError('Unvalidated/unlistened media reference')
                media_files.append(str(path));media_hashes[filename]=metadata['sha256']
            values=fields_for(key,row,realized)
            tags=str(row.Tags).split()
            if 'NeedsReview' not in tags:tags.append('NeedsReview')
            tags.append('Experimental')
            guid=genanki.guid_for(GUID_NAMESPACE,str(key))
            note=genanki.Note(model=model,fields=values,tags=tags,guid=guid,due=int(row['Frequency Rank']))
            deck.add_note(note)
            expected.append({'vocabulary_id':key,'guid':guid,'fields':values,'tags':sorted(set(tags)),
                             'frequency_rank':int(row['Frequency Rank']),'media_filename':filename})
        package=genanki.Package(deck);package.media_files=sorted(set(media_files))
        target=work/'review-candidate.apkg';package.write_to_file(str(target))
        if load_stage(finalized,'review-candidates-v1')[1]!=fh or load_stage(media,'realized-v1')[1]!=mh:raise ValueError('Parent stage changed during package export')
        if source_root and source_notices(source_root,fm.get('source_hashes',{}))[0]!=notice_inventory:raise ValueError('Notice sources changed during packaging')
        if runtime_stamp()!=stamp:raise ValueError('Runtime changed during packaging')
        manifest={'runtime':stamp,'schema_version':1,'profile':'package-v1','finalize_manifest_sha256':fh,'media_manifest_sha256':mh,
            'model_id':MODEL_ID,'deck_id':DECK_ID,'guid_namespace':GUID_NAMESPACE,'field_order':MODEL_FIELDS,
            'notes':len(expected),'scope':'full' if subset is None else f'subset:{subset}',
            'experimental':True,'release_ready':False,'source_clearance':'UNVERIFIED','source_notices_in_deck_description':True,'media_hashes':media_hashes,
            'semantic_notes':expected,'output_hashes':{name:digest(work/name) for name in ['review-candidate.apkg','source-inventory.json','source-notices.html']}}
        verify_package(target,manifest)
        write_json(work/'manifest.json',manifest)
    return {key:value for key,value in manifest.items() if key!='semantic_notes'}


def verify_package(path,manifest):
    """Inspect actual SQLite, fields, tags, due and media bytes; no user collection."""
    with tempfile.TemporaryDirectory(prefix='qv-package-check-') as directory:
        with zipfile.ZipFile(path) as archive:
            collection='collection.anki2'
            if collection not in archive.namelist():raise ValueError('Unsupported package collection format')
            dbpath=Path(directory)/'collection.anki2';dbpath.write_bytes(archive.read(collection))
            db=sqlite3.connect(dbpath)
            try:
                if db.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('Package database integrity failed')
                model=json.loads(db.execute('select models from col').fetchone()[0])[str(MODEL_ID)]
                if [f['name'] for f in model['flds']]!=MODEL_FIELDS:raise ValueError('Field order changed')
                actual={guid:(fields.split('\x1f'),set(tags.split())) for guid,fields,tags in db.execute('select guid,flds,tags from notes')}
                if len(actual)!=manifest['notes']:raise ValueError('Package note count mismatch')
                for expected in manifest['semantic_notes']:
                    if actual.get(expected['guid'])!=(expected['fields'],set(expected['tags'])):raise ValueError('Packaged field/tag mismatch')
                if db.execute('select count(*) from cards').fetchone()[0]!=manifest['notes'] or db.execute('select count(*) from cards where did != ?',(DECK_ID,)).fetchone()[0]:raise ValueError('Card count/deck mismatch')
                if db.execute('select count(*) from notes where mid != ?',(MODEL_ID,)).fetchone()[0]:raise ValueError('Note model mismatch')
                due={guid:value for guid,value in db.execute('select n.guid,c.due from cards c join notes n on n.id=c.nid')}
                if any(due[n['guid']]!=n['frequency_rank'] for n in manifest['semantic_notes']):raise ValueError('New-card position mismatch')
            finally:db.close()
            media=json.loads(archive.read('media'));by_name={name:key for key,name in media.items()}
            if set(by_name)!=set(manifest['media_hashes']):raise ValueError('Media set mismatch')
            import hashlib
            for name,fingerprint in manifest['media_hashes'].items():
                if hashlib.sha256(archive.read(by_name[name])).hexdigest()!=fingerprint:raise ValueError('Packaged media byte mismatch')
    return True
