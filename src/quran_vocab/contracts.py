"""Stage contracts v1; corpus/evidence extraction implemented, downstream stages pending."""
from dataclasses import dataclass

SCHEMA_VERSION = 1

@dataclass(frozen=True)
class Stage:
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    network: bool = False

STAGES = {
    'acquire': Stage(('source-permissions',), ('raw-snapshot',), True),
    'corpus': Stage(('raw-snapshot', 'identity-map'), ('corpus',)),
    'evidence': Stage(('corpus', 'dictionary-snapshots'), ('lexical-evidence', 'proposed-queue')),
    'finalize': Stage(('lexical-evidence', 'decision-revision', 'context-sources'), ('planned-cards', 'qa-reasons')),
    'media': Stage(('planned-cards', 'media-policy'), ('realized-cards', 'media-manifest'), True),
    'package': Stage(('realized-cards', 'media-manifest'), ('apkg',)),
    'frequency': Stage(('corpus',), ('frequency-report',)),
}
# Build stages cannot write durable decisions. Review is a separate explicit operation.
