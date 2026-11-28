"""Protected stage outputs: reserve new directories and publish complete results."""
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import tempfile

@contextmanager
def stage_output(destination: Path, protected=()):
    destination = destination.resolve()
    for item in protected:
        item = Path(item).resolve()
        if destination == item or item in destination.parents or destination in item.parents:
            raise ValueError('Output overlaps a protected input')
    destination.parent.mkdir(parents=True, exist_ok=True)
    # mkdir reserves ownership; a pre-existing directory is never overwritten.
    destination.mkdir()
    temporary = Path(tempfile.mkdtemp(prefix='.stage-', dir=destination))
    try:
        yield temporary
        (temporary / 'complete.json').write_text(json.dumps({'schema_version': 1, 'status': 'complete'}))
        temporary.rename(destination / 'result')
    except BaseException:
        shutil.rmtree(destination)
        raise
