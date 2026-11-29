"""Bounded read-only diagnostics. A probe never starts a model inference turn."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import subprocess

from . import __version__
from .providers import ProviderError

CLI = ('claude', 'codex', 'antigravity', 'opencode')


def executable_version(path):
    if not path:
        return None
    try:
        result = subprocess.run([path, '--version'], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=4, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), check=False)
        if result.returncode or len(result.stdout) > 1000:
            return None
        text = result.stdout.decode('utf-8', errors='replace').strip().splitlines()
        line = text[0] if text else ''
        return line[:120] if line and all(ord(c) >= 32 for c in line) else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def snapshot(hub, *, include_models=True):
    """Caller must run off the UI/MCP request loop; provider probes are bounded."""
    models = hub.discover_models() if include_models else []
    tasks = hub.list_tasks()
    def inspect(pair):
        provider, cfg = pair
        rows = [m for m in models if m.get('provider') == provider]
        recent = [t for t in tasks if t.get('provider') == provider]
        last = recent[0] if recent else {}
        success = next((t for t in recent if t.get('status') == 'succeeded'), {})
        record = {'provider': provider, 'enabled': bool(cfg.get('enabled')), 'installed': None,
                  'executable': None, 'configured_executable': cfg.get('executable'), 'version': None,
                  'model_count': sum(bool(m.get('id')) for m in rows),
                  'discovery': 'disabled' if not cfg.get('enabled') else 'not_checked',
                  'execution_supported': None, 'authentication': 'Not verified by version or model listing',
                  'last_task': {k: last.get(k) for k in ('id', 'model', 'status', 'completed_at', 'review_status')},
                  'last_success': {k: success.get(k) for k in ('id', 'model', 'observed_model', 'completed_at')},
                  'issues': [], 'action': ''}
        if not cfg.get('enabled'):
            return record
        if rows:
            record['discovery'] = 'listed' if record['model_count'] else 'unavailable'
            record['issues'] += [m['reason'] for m in rows if m.get('reason')]
        if provider in CLI:
            try:
                path = hub.providers._executable(provider, cfg)
                record.update(installed=bool(path), executable=path)
                if path:
                    record['version'] = executable_version(path)
                    if cfg.get('executable') and cfg.get('executable').casefold() != path.casefold():
                        record['issues'].append('Using a discovered compatible runtime instead of the saved Desktop path')
                else:
                    record['action'] = 'Install the provider CLI or correct its executable setting, then refresh.'
            except ProviderError as exc:
                record['issues'].append(str(exc))
            if provider == 'codex':
                from .codex_worker import SUPPORTED_VERSIONS
                record['execution_supported'] = record['version'] in SUPPORTED_VERSIONS
                if record['version'] and not record['execution_supported']:
                    record['issues'].append('This Codex CLI version has not passed the worker restriction checks')
                    record['action'] = 'Set up the compatible Codex worker runtime in Diagnostics. Codex Desktop can still lead through MCP.'
            elif provider == 'opencode':
                record['execution_supported'] = False
                record['action'] = 'OpenCode can lead through MCP; response-only worker execution is unsupported.'
            elif record['installed']:
                record['execution_supported'] = True
        elif provider in ('ollama', 'lmstudio') and not record['model_count']:
            record['action'] = 'Start the local model server, load a model and refresh. A listing is not a response test.'
        if not record['action']:
            record['action'] = 'Run a small response test after installing, updating or changing the provider account.'
        return record
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(inspect, hub.config['providers'].items()))
    return {'orchestrator_version': __version__, 'checked_at': datetime.now(timezone.utc).isoformat(),
            'providers': results, 'model_listing_is_not_inference': True,
            'history_scope': 'Last 200 jobs; historical success does not prove current account access',
            'public_server': False}
