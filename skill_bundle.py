"""Create the portable, instruction-only account skill from one canonical source."""
from pathlib import Path
import zipfile

SKILL = Path('agenthub/assets/skills/orchestrator/SKILL.md')


def build_skill_bundle(destination, root=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parent
    data = (root / SKILL).read_bytes()
    if len(data) > 32768 or not data.startswith(b'---\nname: orchestrator\n'):
        raise ValueError('Invalid orchestrator skill payload')
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    item = zipfile.ZipInfo('orchestrator/SKILL.md', date_time=(2026, 1, 1, 0, 0, 0))
    item.compress_type = zipfile.ZIP_DEFLATED
    item.external_attr = 0o100644 << 16
    with zipfile.ZipFile(destination, 'w') as archive:
        archive.writestr(item, data)
    return destination
