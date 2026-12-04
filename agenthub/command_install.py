"""Install the portable /orchestrator skill for compatible local profiles.

Only a hash-matched file owned by this installer may be replaced. This does
not configure Claude Desktop Chat/Cowork account skills or install a provider.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import uuid

from . import __version__
from .fileio import atomic_write, check_write_path


MANIFEST = '.lao-install.json'
OWNER = 'local-agent-orchestrator'
MAX_BYTES = 1024 * 1024


def command_targets(home=None, environ=None):
    home = Path(home or Path.home()).absolute()
    env = os.environ if environ is None else environ
    codex = Path(env['CODEX_HOME']) if env.get('CODEX_HOME') else home / '.codex'
    return [
        {'id': 'codex', 'name': 'Codex /orchestrator', 'root': codex,
         'path': str(codex / 'skills/orchestrator')},
        {'id': 'claude-code', 'name': 'Claude Code /orchestrator (including Desktop Code)',
         'root': home / '.claude', 'path': str(home / '.claude/skills/orchestrator')},
        {'id': 'antigravity', 'name': 'Antigravity /orchestrator',
         'root': home / '.gemini', 'path': str(home / '.gemini/config/skills/orchestrator')},
    ]


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _read_file(path):
    check_write_path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('Existing skill or ownership record is too large; left unchanged.')
    return path.read_bytes()


def _create_file(path, data):
    """Publish a complete new file without replacing a concurrent creation."""
    check_write_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    check_write_path(path)
    fd, name = tempfile.mkstemp(prefix='.lao-command-', dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        check_write_path(path)
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def install_command(destination, *, payload=None, home=None, profile_root=None):
    """Install one skill; return an outcome without loading or invoking a host."""
    target = Path(destination)
    home = Path(home or Path.home()).absolute()
    root = Path(profile_root) if profile_root is not None else target.parent.parent
    # Do not normalize away links or accept a relative CODEX_HOME.
    for path in (target, root):
        check_write_path(path)
    absolute = target.is_absolute() and root.is_absolute()
    target = Path(os.path.abspath(target))
    root = Path(os.path.abspath(root))
    if (not target.is_absolute() or not root.is_absolute()
            or not absolute
            or home == Path(home.anchor) or root in (Path(root.anchor), home)
            or target in (Path(target.anchor), home)
            or target in home.parents or root in home.parents
            or target.name != 'orchestrator' or target.parent.name != 'skills'
            or not target.is_relative_to(root)):
        raise ValueError('Unsafe profile skill destination; left unchanged.')
    skill = target / 'SKILL.md'
    manifest = target / MANIFEST
    for path in (target, skill, manifest):
        check_write_path(path)
    source = Path(payload) if payload is not None else Path(__file__).parent / 'assets/skills/orchestrator/SKILL.md'
    try:
        data = source.read_bytes() if source.stat().st_size <= MAX_BYTES else b''
    except (OSError, ValueError):
        raise ValueError('Bundled orchestrator skill is missing or unreadable; reinstall the application.') from None
    if not data:
        raise ValueError('Bundled orchestrator skill is missing or unreadable; reinstall the application.')
    old = _read_file(skill) if skill.exists() else None
    # An identical unmanaged skill is usable, but does not become installer-owned.
    if old == data:
        return {'status': 'already installed', 'reason': '', 'changed': False, 'reload_required': True}
    previous_manifest = None
    if manifest.exists():
        previous_manifest = _read_file(manifest)
        try:
            record = json.loads(previous_manifest)
        except (ValueError, UnicodeError):
            raise ValueError('Skill ownership record is invalid; left unchanged.') from None
        if (not isinstance(record, dict) or record.get('owner') != OWNER
                or record.get('schema') != 1 or record.get('skill') != 'orchestrator'
                or not isinstance(record.get('files'), dict)
                or set(record['files']) != {'SKILL.md'}
                or old is None or record['files']['SKILL.md'] != _digest(old)):
            raise ValueError('Existing skill was edited or is not installer-owned; left unchanged.')
    elif old is not None or (target.exists() and any(target.iterdir())):
        raise ValueError('Existing skill is not installer-owned; left unchanged.')
    encoded = (json.dumps({'owner': OWNER, 'schema': 1, 'skill': 'orchestrator',
                          'version': __version__, 'files': {'SKILL.md': _digest(data)}}, indent=2) + '\n').encode('utf-8')
    target.mkdir(parents=True, exist_ok=True)
    check_write_path(target)
    result = {'status': 'installed', 'reason': '', 'changed': True, 'reload_required': True}
    if old is None:
        _create_file(skill, data)
        try:
            _create_file(manifest, encoded)
        except (OSError, ValueError):
            # Keep a complete usable skill, and never delete a concurrent file.
            # A retry recognizes these identical bytes without claiming ownership.
            raise OSError('Could not finish skill ownership record') from None
    else:
        # Recheck immediately before replacement; fileio also rejects links/reparse
        # points. These checks do not isolate against hostile same-user processes.
        if _read_file(skill) != old or _read_file(manifest) != previous_manifest:
            raise ValueError('Skill changed during setup; close the host and retry.')
        backup = target / ('SKILL.md.lao-backup-' + uuid.uuid4().hex)
        _create_file(backup, old)
        if _read_file(skill) != old or _read_file(manifest) != previous_manifest:
            raise ValueError('Skill changed during setup; close the host and retry.')
        atomic_write(skill, data=data)
        try:
            if _read_file(manifest) != previous_manifest:
                raise ValueError('Skill changed during setup; close the host and retry.')
            atomic_write(manifest, data=encoded)
        except (OSError, ValueError):
            if _read_file(skill) == data:
                atomic_write(skill, data=old)
            raise
        result.update(status='updated', backup=str(backup))
    return result


def register_default_commands(*, home=None, environ=None, detailed=False, payload=None):
    """Attempt every local skill independently and sanitize failure details."""
    outcomes = []
    for target in command_targets(home, environ):
        item = {key: target[key] for key in ('id', 'name', 'path')}
        try:
            item.update(install_command(target['path'], profile_root=target['root'], home=home, payload=payload))
        except ValueError as exc:
            # Only our bounded messages are surfaced; fileio errors are generalized.
            reason = str(exc) if str(exc) in _SAFE_REASONS else 'Destination is unsafe or unreadable; left unchanged.'
            item.update(status='unchanged', reason=reason, changed=False, reload_required=False)
        except OSError:
            item.update(status='needs attention', reason='Could not complete skill installation; inspect the skill folder and backups, check permissions and retry.',
                        changed=None, reload_required=False)
        outcomes.append(item)
    if detailed:
        return outcomes
    return [item['name'] + ': ' + item['status'] + ((' — ' + item['reason']) if item['reason'] else '') for item in outcomes]


_SAFE_REASONS = {
    'Unsafe profile skill destination; left unchanged.',
    'Bundled orchestrator skill is missing or unreadable; reinstall the application.',
    'Existing skill or ownership record is too large; left unchanged.',
    'Skill ownership record is invalid; left unchanged.',
    'Existing skill was edited or is not installer-owned; left unchanged.',
    'Existing skill is not installer-owned; left unchanged.',
    'Skill changed during setup; close the host and retry.',
}
