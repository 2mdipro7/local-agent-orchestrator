"""Static identity metadata. Icons are hints; each host controls rendering."""
import base64
from functools import lru_cache
from pathlib import Path

SUPPORTED_PROTOCOLS = ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25')
ICON_PROTOCOL = '2025-11-25'
TOOL_PRESENTATION = {
    'hub_status': ('Orchestrator status', 'activity'),
    'list_models': ('Available models', 'models'),
    'diagnose_providers': ('Connection diagnostics', 'connection'),
    'performance_report': ('Observed performance', 'activity'),
    'recommend_workers': ('Worker recommendations', 'models'),
    'preview_skills': ('Preview relevant skills', 'skills'),
    'list_skills': ('Shared skill library', 'skills'),
    'read_skill': ('Read shared skill', 'skills'),
    'submit_task': ('Delegate task', 'send'),
    'list_tasks': ('Delegated tasks', 'tasks'),
    'get_task': ('Task status and review', 'tasks'),
    'cancel_task': ('Cancel delegated task', 'stop'),
    'read_artifact': ('Read task artifact', 'artifact'),
    'review_task': ('Record lead review', 'review'),
    'connection_config': ('Orchestrator connection', 'connection'),
}


@lru_cache(maxsize=20)
def _icon_src(name, dark):
    # Only compile-time names are accepted; no user paths or network fetches.
    if name not in {'orchestrator', *(item[1] for item in TOOL_PRESENTATION.values())}:
        raise ValueError('Unknown bundled icon')
    path = Path(__file__).parent / 'assets/icons' / (name + ('-dark' if dark else '') + '.png')
    raw = path.read_bytes()
    if len(raw) > 16384 or not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Invalid bundled icon')
    return 'data:image/png;base64,' + base64.b64encode(raw).decode('ascii')


def icons(name):
    try:
        return [{'src': _icon_src(name, dark), 'mimeType': 'image/png', 'sizes': ['96x96'],
                 'theme': 'dark' if dark else 'light'} for dark in (False, True)]
    except (OSError, ValueError):
        # Cosmetic asset damage must not prevent delegation or connection.
        return []


def server_info(version, protocol):
    info = {'name': 'local-agent-orchestrator', 'version': version}
    if protocol >= '2025-06-18':
        info['title'] = 'Local Agent Orchestrator'
    if protocol == ICON_PROTOCOL:
        info.update(icons=icons('orchestrator'), description='Local model delegation and shared skills')
    return info


def tool_metadata(name, protocol):
    title, symbol = TOOL_PRESENTATION[name]
    result = {'title': title} if protocol >= '2025-06-18' else {}
    if protocol == ICON_PROTOCOL:
        result['icons'] = icons(symbol)
    return result
