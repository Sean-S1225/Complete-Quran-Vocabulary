"""Add private non-secret baseline metadata to an existing protected snapshot."""
import csv,json,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve(); backup=Path(sys.argv[2]).resolve()
values={'credential-disposition.json':json.dumps({'rotation':'UNVERIFIED; account owner must resolve revocation', 'exposure':'Historical sharing unknown; current source uses environment'},indent=2)}
with (root/'final_anki_lexicon.csv').open(encoding='utf-8-sig',newline='') as stream:
 values['baseline-ids.json']=json.dumps([r['Vocabulary ID'] for r in csv.DictReader(stream)],ensure_ascii=False)
result=subprocess.run([str(root/'CompleteQuranVocabulary/bin/python'),'-m','pip','freeze'],capture_output=True,text=True,check=True)
values['environment.txt']=result.stdout
for name,value in values.items():
 p=backup/name
 with p.open('x') as stream:stream.write(value)
 p.chmod(0o600)
print('Recorded private ID/environment/credential-disposition metadata; no credential values included')
