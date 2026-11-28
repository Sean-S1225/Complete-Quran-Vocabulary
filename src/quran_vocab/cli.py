"""Small offline CLI foundation; computational stages are deliberately not extracted yet."""
import argparse
import json
from .contracts import SCHEMA_VERSION, STAGES


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['stages'])
    args = parser.parse_args(argv)
    if args.command == 'stages':
        print(json.dumps({'schema_version': SCHEMA_VERSION,
                          'stages': {name: vars(stage) for name, stage in STAGES.items()}}, indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
