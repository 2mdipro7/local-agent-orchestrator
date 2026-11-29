"""Explicit provisioning of a pinned, independent Windows Codex worker runtime.

Discovery never downloads or executes anything. Path checks reject existing
links; this is not isolation from other processes running as the same user.
"""
import gzip
import hashlib
import http.client
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import platform
import stat
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

from .codex_worker import SUPPORTED_VERSIONS
from .fileio import check_write_path


VERSION = '0.169.0-alpha.11.1'
_BASE_URL = 'https://github.com/openai/codex/releases/download/rust-v' + VERSION + '/'
_ARCHIVE_MEMBER = 'codex-x86_64-pc-windows-msvc.exe'
_ARCHIVE_URL = _BASE_URL + _ARCHIVE_MEMBER + '.tar.gz'
_ARCHIVE_SHA256 = 'b6bba2d00616086206da4a3316891b89eda673f8b5642fbe3b08f5c46c6a1a9a'
_ARCHIVE_SIZE = 129482865
_EXE_SHA256 = 'a473edef0d52c4ffa067060ddd48a3d85720a3256cbd0510aab71d406f3af744'
_EXE_SIZE = 382514992
_TEXT_BASE_URL = 'https://raw.githubusercontent.com/openai/codex/rust-v' + VERSION + '/'
_TEXT_FILES = {
    'LICENSE': (_TEXT_BASE_URL + 'LICENSE', 'd17f227e4df5da1600391338865ce0f3055211760a36688f816941d58232d8dc'),
    'NOTICE': (_TEXT_BASE_URL + 'NOTICE', '9d71575ecfd9a843fc1677b0efb08053c6ba9fd686a0de1a6f5382fd3c220915'),
}
_ARCHIVE_LIMIT = 140 * 1024 * 1024
_EXE_LIMIT = 400 * 1024 * 1024
_TEXT_LIMIT = 64 * 1024
_CHUNK = 64 * 1024
_NETWORK_TIMEOUT = 15
_DOWNLOAD_SECONDS = 300
_FILES = ('codex.exe', 'LICENSE', 'NOTICE')


class _ProvisionError(Exception):
    """Messages are authored here; never include remote exception bodies."""


def _runtime_location(destination):
    if 'codex-cli ' + VERSION not in SUPPORTED_VERSIONS:
        raise _ProvisionError('The managed Codex version is not supported by this worker adapter.')
    if destination is None:
        if os.name != 'nt' or platform.machine().lower() not in ('amd64', 'x86_64'):
            raise _ProvisionError('The managed Codex runtime currently requires Windows x64.')
        local = os.environ.get('LOCALAPPDATA')
        if not local or not Path(local).is_absolute():
            raise _ProvisionError('The current user application-data directory is unavailable.')
        path = Path(local) / 'LocalAgentOrchestrator' / 'runtimes' / 'codex' / VERSION
    else:
        # Private override for synthetic tests, never a user-selected install root.
        path = Path(destination)
        if not path.is_absolute() or '..' in path.parts:
            raise _ProvisionError('The test runtime directory must be an absolute bounded path.')
    path = path.absolute()
    if path == Path(path.anchor) or path == Path.home().absolute():
        raise _ProvisionError('The runtime directory cannot be a filesystem root or home directory.')
    return path


def _runtime_dir(destination):
    path = _runtime_location(destination)
    check_write_path(path)
    if path.exists() and not path.is_dir():
        raise _ProvisionError('The runtime directory is occupied by a file.')
    for name in _FILES:
        check_write_path(path / name)
        if (path / name).exists() and not (path / name).is_file():
            raise _ProvisionError('A runtime file destination is occupied by a directory.')
    return path


def _verified_file(path, digest, *, size=None, limit=None):
    check_write_path(path)
    try:
        before = path.stat()
    except FileNotFoundError:
        return False
    if (not stat.S_ISREG(before.st_mode) or (size is not None and before.st_size != size)
            or (limit is not None and before.st_size > limit)):
        return False
    identity = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(_CHUNK), b''):
            hasher.update(block)
    check_write_path(path)
    after = path.stat()
    unchanged = identity == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if unchanged and hasher.hexdigest() == digest:
        return True
    return False


def _verified_runtime(path):
    if not _verified_file(path / 'codex.exe', _EXE_SHA256, size=_EXE_SIZE):
        return False
    return all(_verified_file(path / name, digest, limit=_TEXT_LIMIT)
               for name, (_, digest) in _TEXT_FILES.items())


def managed_codex_executable(*, _destination=None):
    """Return the absolute verified worker path, or None; never use the network.

    `_destination` is reserved for tests. Production callers must omit it.
    A runtime includes the pinned executable, LICENSE and NOTICE.
    """
    try:
        path = _runtime_dir(_destination)
        return str(path / 'codex.exe') if _verified_runtime(path) else None
    except (OSError, ValueError, _ProvisionError):
        return None


@contextmanager
def _held_binary(path):
    if os.name != 'nt':
        with path.open('rb') as stream:
            yield stream
        return
    import ctypes
    from ctypes import wintypes
    import msvcrt
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    # GENERIC_READ, FILE_SHARE_READ only, OPEN_EXISTING, OPEN_REPARSE_POINT.
    # The open handle denies writes/deletion/replacement until caller execution ends.
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x00200080, None)
    if handle == ctypes.c_void_p(-1).value:
        raise OSError('The managed runtime could not be locked for verified execution.')
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    with os.fdopen(descriptor, 'rb') as stream:
        yield stream


@contextmanager
def verified_runtime(executable, *, _destination=None):
    """Hold and hash a managed binary through execution; pass custom paths through.

    The Windows managed handle permits read sharing only, preventing writes or
    replacement while held. Failures raise RuntimeError without remote details.
    `_destination` is reserved for tests. No executable is launched here.
    """
    try:
        expected = _runtime_location(_destination) / 'codex.exe'
    except _ProvisionError:
        if _destination is not None:
            raise RuntimeError('The test runtime directory is invalid or unsupported.') from None
        # No managed Windows runtime can be selected on an unsupported platform.
        yield executable
        return
    if os.path.normcase(os.path.abspath(executable)) != os.path.normcase(str(expected)):
        yield executable
        return
    with ExitStack() as handles:
        try:
            path = _runtime_dir(_destination)
            stream = handles.enter_context(_held_binary(path / 'codex.exe'))
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size != _EXE_SIZE:
                raise _ProvisionError('The managed Codex executable has an unexpected size.')
            hasher = hashlib.sha256()
            for block in iter(lambda: stream.read(_CHUNK), b''):
                hasher.update(block)
            if hasher.hexdigest() != _EXE_SHA256:
                raise _ProvisionError('The managed Codex executable failed its pinned hash check.')
            if not all(_verified_file(path / name, digest, limit=_TEXT_LIMIT)
                       for name, (_, digest) in _TEXT_FILES.items()):
                raise _ProvisionError('The managed Codex runtime notices failed verification.')
            check_write_path(path / 'codex.exe')
        except (OSError, ValueError, _ProvisionError):
            raise RuntimeError('The managed Codex runtime could not be verified and locked; provision it again before use.') from None
        yield str(path / 'codex.exe')


def _allowed_url(url):
    parsed = urllib.parse.urlsplit(url)
    return (parsed.scheme == 'https' and parsed.hostname in
            ('github.com', 'release-assets.githubusercontent.com', 'raw.githubusercontent.com')
            and parsed.port in (None, 443) and not parsed.username and not parsed.password)


class _OfficialRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        if not _allowed_url(newurl):
            raise _ProvisionError('The Codex download redirected outside the official HTTPS hosts.')
        return super().redirect_request(request, fp, code, message, headers, newurl)


def _open_url(url):
    opener = urllib.request.build_opener(_OfficialRedirects())
    return opener.open(urllib.request.Request(url, headers={'User-Agent': 'LocalAgentOrchestrator-runtime'}),
                       timeout=_NETWORK_TIMEOUT)


def _download(url, path, digest, limit, deadline, *, size=None):
    if url not in (_ARCHIVE_URL, *(item[0] for item in _TEXT_FILES.values())) or not _allowed_url(url):
        raise _ProvisionError('The Codex runtime source is not an approved pinned URL.')
    hasher, count = hashlib.sha256(), 0
    with _open_url(url) as response, path.open('xb') as output:
        if not _allowed_url(response.geturl()):
            raise _ProvisionError('The Codex download did not use an official HTTPS host.')
        read = getattr(response, 'read1', response.read)
        while True:
            if time.monotonic() > deadline:
                raise _ProvisionError('The Codex download exceeded five minutes; retry provisioning.')
            block = read(min(_CHUNK, limit - count + 1))
            if not block:
                break
            count += len(block)
            if count > limit:
                raise _ProvisionError('The Codex download exceeded its size limit.')
            output.write(block)
            hasher.update(block)
    if (size is not None and count != size) or hasher.hexdigest() != digest:
        raise _ProvisionError('The Codex download failed its pinned size/hash check; retry from the official source.')


class _BoundedTarStream:
    def __init__(self, stream):
        self.stream, self.count = stream, 0

    def read(self, size):
        remaining = _EXE_LIMIT + 1024 * 1024 - self.count
        block = self.stream.read(min(size, remaining + 1))
        self.count += len(block)
        if self.count > _EXE_LIMIT + 1024 * 1024:
            raise _ProvisionError('The Codex archive exceeded its expanded size limit.')
        return block


def _extract_executable(archive, destination):
    found, total, count = False, 0, 0
    with archive.open('rb') as compressed, gzip.GzipFile(fileobj=compressed) as expanded:
        with tarfile.open(fileobj=_BoundedTarStream(expanded), mode='r|') as bundle:
            for member in bundle:
                count += 1
                total += member.size
                if count > 64 or member.size < 0 or total > _EXE_LIMIT:
                    raise _ProvisionError('The Codex archive exceeded its member/size limits.')
                if member.name != _ARCHIVE_MEMBER:
                    continue
                if found or not member.isfile() or member.size != _EXE_SIZE:
                    raise _ProvisionError('The Codex archive executable member is invalid or duplicated.')
                found = True
                with bundle.extractfile(member) as source, destination.open('xb') as output:
                    written = 0
                    for block in iter(lambda: source.read(_CHUNK), b''):
                        written += len(block)
                        if written > _EXE_LIMIT:
                            raise _ProvisionError('The Codex executable exceeded its size limit.')
                        output.write(block)
    if not found or not _verified_file(destination, _EXE_SHA256, size=_EXE_SIZE):
        raise _ProvisionError('The Codex executable failed its pinned member/hash check.')


def _remove_owned_files(directory, names):
    for name in names:
        path = directory / name
        check_write_path(path)
        path.unlink(missing_ok=True)
    directory.rmdir()


def _progress(callback, message):
    if callback:
        try:
            callback(message)
        except Exception:
            raise _ProvisionError('The provisioning progress callback failed; no runtime was published.') from None


def provision_codex_runtime(progress=None, *, _destination=None):
    """Explicitly acquire the pinned runtime and return a sanitized report.

    `progress`, if supplied, receives human-readable stage strings. Reports use
    ok/status/version/executable/error/warnings; status is installed, reused, or
    error. No sign-in, execution, profile edit, PATH edit, or paid API is involved.
    `_destination` is reserved for tests; production callers must omit it.
    """
    report = {'ok': False, 'status': 'error', 'version': VERSION, 'executable': None,
              'error': None, 'warnings': []}
    stage = None
    lock = None
    lock_fd = None
    try:
        path = _runtime_dir(_destination)
        if _verified_runtime(path):
            report.update(ok=True, status='reused', executable=str(path / 'codex.exe'))
            return report
        path.parent.mkdir(parents=True, exist_ok=True)
        check_write_path(path.parent)
        lock = path.parent / ('.' + path.name + '.provision-lock')
        check_write_path(lock)
        try:
            lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            lock = None
            raise _ProvisionError('Codex runtime provisioning is already in progress; retry after it finishes.') from None
        if _verified_runtime(path):
            report.update(ok=True, status='reused', executable=str(path / 'codex.exe'))
            return report
        stage = Path(tempfile.mkdtemp(prefix='.codex-runtime-', dir=path.parent))
        payload = stage / 'payload'
        payload.mkdir()
        _progress(progress, 'Downloading the verified Codex worker runtime…')
        deadline = time.monotonic() + _DOWNLOAD_SECONDS
        _download(_ARCHIVE_URL, stage / 'archive.tar.gz', _ARCHIVE_SHA256,
                  _ARCHIVE_LIMIT, deadline, size=_ARCHIVE_SIZE)
        _extract_executable(stage / 'archive.tar.gz', payload / 'codex.exe')
        for name, (url, digest) in _TEXT_FILES.items():
            _download(url, payload / name, digest, _TEXT_LIMIT, deadline)
            (payload / name).read_text(encoding='utf-8')
        if not _verified_runtime(payload):
            raise _ProvisionError('The staged Codex runtime failed verification.')
        _progress(progress, 'Installing the verified Codex worker runtime…')
        # Publish a fully verified directory on the same volume. If a previous
        # directory exists, preserve it until publication succeeds and roll back
        # the rename on failure. Never recursively delete a user directory.
        previous = stage / 'previous'
        check_write_path(path)
        check_write_path(payload)
        existed = path.exists()
        if existed:
            os.replace(path, previous)
        try:
            check_write_path(path)
            os.replace(payload, path)
        except BaseException:
            if existed:
                os.replace(previous, path)
            raise
        report.update(ok=True, status='installed', executable=str(path / 'codex.exe'))
        if existed:
            report['preserved_previous_runtime'] = str(previous)
            try:
                if set(p.name for p in previous.iterdir()) <= set(_FILES):
                    _remove_owned_files(previous, _FILES)
                else:
                    report['warnings'].append('Previous runtime directory contained other files and was preserved.')
                if not previous.exists():
                    report.pop('preserved_previous_runtime', None)
            except (OSError, ValueError):
                report['warnings'].append('Previous runtime files were retained in the managed staging directory.')
    except _ProvisionError as error:
        report['error'] = str(error)
    except PermissionError:
        report['error'] = 'Access to the managed Codex runtime was denied; close any worker using it and check directory permissions.'
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError):
        report['error'] = 'The official Codex runtime download failed; check the connection and retry provisioning.'
    except (tarfile.TarError, EOFError, gzip.BadGzipFile, UnicodeError, zlib.error):
        report['error'] = 'The official Codex runtime archive or notice text was invalid; retry provisioning.'
    except ValueError:
        report['error'] = 'The managed Codex runtime path is linked or invalid; choose a normal application-data directory.'
    except OSError:
        report['error'] = 'The managed Codex runtime could not be written; check free space and directory access.'
    finally:
        if stage is not None:
            try:
                if (stage / 'payload').exists():
                    _remove_owned_files(stage / 'payload', _FILES)
                check_write_path(stage / 'archive.tar.gz')
                (stage / 'archive.tar.gz').unlink(missing_ok=True)
                if not (stage / 'previous').exists():
                    stage.rmdir()
                else:
                    report['preserved_previous_runtime'] = str(stage / 'previous')
            except (OSError, ValueError):
                report['warnings'].append('An owned temporary runtime file could not be removed.')
        if lock_fd is not None:
            os.close(lock_fd)
            try:
                check_write_path(lock)
                lock.unlink()
            except (OSError, ValueError):
                report['warnings'].append('The provisioning lock could not be removed; check the managed runtime directory.')
    return report
