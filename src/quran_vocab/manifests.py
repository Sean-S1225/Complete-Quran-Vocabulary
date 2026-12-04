"""Hash-checked local artifact links. Hashes require a trusted originating build."""
import json
from pathlib import Path
from .pipeline import digest


def primitive(value):
    if isinstance(value,dict):return {str(k):primitive(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [primitive(v) for v in value]
    if hasattr(value,'item'):return value.item()
    return value


def write_json(path,value):
    Path(path).write_text(json.dumps(primitive(value),indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False))


def load_stage(directory,expected_profile=None,required=()):
    directory=Path(directory).resolve()
    if not (directory/'complete.json').is_file():raise ValueError('Incomplete artifact stage')
    path=directory/'manifest.json';manifest=json.loads(path.read_text())
    if expected_profile and manifest.get('profile')!=expected_profile:raise ValueError('Artifact profile mismatch')
    if not set(required)<=set(manifest.get('output_hashes',{})):raise ValueError('Required artifact hash absent')
    for name,fingerprint in manifest.get('output_hashes',{}).items():
        if Path(name).name!=name or digest(directory/name)!=fingerprint:raise ValueError(f'Artifact mismatch: {name}')
    return manifest,digest(path)


def runtime_stamp():
    import platform
    from importlib.metadata import version,PackageNotFoundError
    root=Path(__file__).parent
    packages={}
    for name in ['pandas','numpy','pyarrow','genanki','requests']:
        try:packages[name]=version(name)
        except PackageNotFoundError:packages[name]=None
    return {'python':platform.python_version(),'packages':packages,
            'code_hashes':{str(path.relative_to(root)):digest(path) for path in root.rglob('*.py')}}
