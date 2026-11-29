import hashlib
import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from agenthub import codex_runtime as runtime


EXE = b'MZ-synthetic-verified-runtime'
LICENSE = b'Apache License, Version 2.0\n'
NOTICE = b'OpenAI Codex\nSynthetic test notice\n'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def archive(executable=EXE, extras=(), expected_type=tarfile.REGTYPE, duplicate=False):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w:gz') as bundle:
        for name, data, kind in (*extras, (runtime._ARCHIVE_MEMBER, executable, expected_type)):
            member = tarfile.TarInfo(name)
            member.type = kind
            if kind == tarfile.SYMTYPE:
                member.linkname = '../../outside'
            member.size = len(data) if kind == tarfile.REGTYPE else 0
            bundle.addfile(member, io.BytesIO(data) if member.size else None)
        if duplicate:
            member = tarfile.TarInfo(runtime._ARCHIVE_MEMBER)
            member.size = len(executable)
            bundle.addfile(member, io.BytesIO(executable))
    return output.getvalue()


class Response(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self.url = url

    def geturl(self):
        return self.url


class CodexRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.target = Path(self.folder.name) / 'runtimes' / runtime.VERSION
        self.bundle = archive()
        self.responses = {
            runtime._ARCHIVE_URL: self.bundle,
            runtime._TEXT_BASE_URL + 'LICENSE': LICENSE,
            runtime._TEXT_BASE_URL + 'NOTICE': NOTICE,
        }
        for name, value in {
            '_ARCHIVE_SHA256': sha(self.bundle), '_ARCHIVE_SIZE': len(self.bundle),
            '_EXE_SHA256': sha(EXE), '_EXE_SIZE': len(EXE),
            '_TEXT_FILES': {
                'LICENSE': (runtime._TEXT_BASE_URL + 'LICENSE', sha(LICENSE)),
                'NOTICE': (runtime._TEXT_BASE_URL + 'NOTICE', sha(NOTICE)),
            },
        }.items():
            replacement = patch.object(runtime, name, value)
            replacement.start()
            self.addCleanup(replacement.stop)
        transport = patch.object(runtime, '_open_url', side_effect=self.open_url)
        self.transport = transport.start()
        self.addCleanup(transport.stop)

    def open_url(self, url):
        return Response(self.responses[url], url)

    def provision(self, **kwargs):
        return runtime.provision_codex_runtime(_destination=self.target, **kwargs)

    def existing(self):
        self.target.mkdir(parents=True, exist_ok=True)
        for name, data in [('codex.exe', EXE), ('LICENSE', LICENSE), ('NOTICE', NOTICE)]:
            (self.target / name).write_bytes(data)

    def assert_no_temporary_files(self):
        if self.target.parent.exists():
            self.assertEqual(list(self.target.parent.glob('.codex-runtime-*')), [])
            self.assertEqual(list(self.target.parent.glob('*.provision-lock')), [])
            self.assertEqual(list(self.target.parent.glob('.*.provision-lock')), [])

    def test_synthetic_provision_and_read_only_reuse(self):
        progress = []
        report = self.provision(progress=progress.append)
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['status'], 'installed')
        self.assertEqual(report['executable'], str(self.target / 'codex.exe'))
        self.assertEqual((self.target / 'codex.exe').read_bytes(), EXE)
        self.assertEqual((self.target / 'LICENSE').read_bytes(), LICENSE)
        self.assertEqual((self.target / 'NOTICE').read_bytes(), NOTICE)
        self.assertEqual([call.args[0] for call in self.transport.call_args_list],
                         [runtime._ARCHIVE_URL, *(url for url, _ in runtime._TEXT_FILES.values())])
        self.assertEqual(len(progress), 2)
        self.assert_no_temporary_files()
        self.transport.reset_mock()
        self.assertEqual(runtime.managed_codex_executable(_destination=self.target), report['executable'])
        self.assertEqual(self.provision()['status'], 'reused')
        self.transport.assert_not_called()

    def test_discovery_never_downloads_or_creates_directories(self):
        self.assertIsNone(runtime.managed_codex_executable(_destination=self.target))
        self.assertFalse(self.target.parent.exists())
        self.transport.assert_not_called()

    def test_default_location_uses_per_user_versioned_directory(self):
        with patch.dict(os.environ, {'LOCALAPPDATA': self.folder.name}), patch.object(runtime.platform, 'machine', return_value='AMD64'):
            if os.name == 'nt':
                expected = Path(self.folder.name) / 'LocalAgentOrchestrator/runtimes/codex' / runtime.VERSION
                self.assertEqual(runtime._runtime_dir(None), expected)
                self.assertIsNone(runtime.managed_codex_executable())
                self.assertFalse(expected.exists())
        self.transport.assert_not_called()

    def test_archive_and_executable_tampering_rejected(self):
        self.responses[runtime._ARCHIVE_URL] = self.bundle + b'tamper'
        report = self.provision()
        self.assertFalse(report['ok'])
        self.assertIn('hash', report['error'])
        self.assertFalse(self.target.exists())
        self.assert_no_temporary_files()
        bad = archive(executable=b'X' * len(EXE))
        self.responses[runtime._ARCHIVE_URL] = bad
        with patch.object(runtime, '_ARCHIVE_SHA256', sha(bad)), patch.object(runtime, '_ARCHIVE_SIZE', len(bad)):
            report = self.provision()
        self.assertFalse(report['ok'])
        self.assertIn('hash', report['error'])
        self.assert_no_temporary_files()

    def test_same_size_restored_mtime_tamper_is_never_cached(self):
        self.existing()
        self.assertIsNotNone(runtime.managed_codex_executable(_destination=self.target))
        exe = self.target / 'codex.exe'
        before = exe.stat()
        exe.write_bytes(b'X' * len(EXE))
        os.utime(exe, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertEqual(exe.stat().st_size, before.st_size)
        self.assertEqual(exe.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertIsNone(runtime.managed_codex_executable(_destination=self.target))
        with self.assertRaisesRegex(RuntimeError, 'verified and locked'):
            with runtime.verified_runtime(str(exe), _destination=self.target):
                self.fail('Tampered managed runtime was yielded')

    def test_traversal_absolute_and_unrelated_members_are_never_extracted(self):
        extras = [('../../outside', b'bad', tarfile.REGTYPE),
                  ('/absolute', b'bad', tarfile.REGTYPE),
                  ('link', b'', tarfile.SYMTYPE)]
        bundle = archive(extras=extras)
        self.responses[runtime._ARCHIVE_URL] = bundle
        with patch.object(runtime, '_ARCHIVE_SHA256', sha(bundle)), patch.object(runtime, '_ARCHIVE_SIZE', len(bundle)):
            self.assertTrue(self.provision()['ok'])
        self.assertEqual(set(p.name for p in self.target.iterdir()), set(runtime._FILES))
        self.assertFalse((Path(self.folder.name) / 'outside').exists())
        self.assert_no_temporary_files()

    def test_expected_member_cannot_be_link_or_duplicated(self):
        for bundle in (archive(expected_type=tarfile.SYMTYPE), archive(duplicate=True)):
            with self.subTest(bundle=sha(bundle)):
                self.responses[runtime._ARCHIVE_URL] = bundle
                with patch.object(runtime, '_ARCHIVE_SHA256', sha(bundle)), patch.object(runtime, '_ARCHIVE_SIZE', len(bundle)):
                    self.assertFalse(self.provision()['ok'])
                self.assert_no_temporary_files()

    def test_download_size_and_expanded_size_limits(self):
        with patch.object(runtime, '_ARCHIVE_LIMIT', len(self.bundle) - 1):
            self.assertIn('size limit', self.provision()['error'])
        with patch.object(runtime, '_EXE_LIMIT', len(EXE) - 1):
            self.assertIn('size limits', self.provision()['error'])
        self.assert_no_temporary_files()

    def test_failed_network_preserves_existing_files_and_sanitizes_details(self):
        self.existing()
        (self.target / 'codex.exe').write_bytes(b'old-invalid-runtime')
        original = {p.name: p.read_bytes() for p in self.target.iterdir()}
        self.transport.side_effect = urllib.error.URLError('private proxy credential/path')
        report = self.provision()
        self.assertFalse(report['ok'])
        self.assertNotIn('private', str(report))
        self.assertEqual({p.name: p.read_bytes() for p in self.target.iterdir()}, original)
        self.assert_no_temporary_files()

    def test_failed_notice_download_preserves_existing_directory(self):
        self.existing()
        (self.target / 'codex.exe').write_bytes(b'old')
        original = {p.name: p.read_bytes() for p in self.target.iterdir()}
        self.responses[runtime._TEXT_BASE_URL + 'NOTICE'] = b'tampered notice'
        self.assertFalse(self.provision()['ok'])
        self.assertEqual({p.name: p.read_bytes() for p in self.target.iterdir()}, original)
        self.assert_no_temporary_files()

    def test_network_deadline_and_progress_failure_clean_owned_staging(self):
        with patch.object(runtime, '_DOWNLOAD_SECONDS', -1):
            self.assertIn('five minutes', self.provision()['error'])
        self.assert_no_temporary_files()
        def broken_progress(message):
            raise RuntimeError('private callback text')
        report = self.provision(progress=broken_progress)
        self.assertFalse(report['ok'])
        self.assertNotIn('private', str(report))
        self.assert_no_temporary_files()

    def test_existing_lock_prevents_duplicate_download_and_is_preserved(self):
        self.target.parent.mkdir(parents=True)
        lock = self.target.parent / ('.' + self.target.name + '.provision-lock')
        lock.write_bytes(b'existing task')
        self.assertIn('already in progress', self.provision()['error'])
        self.assertEqual(lock.read_bytes(), b'existing task')
        self.transport.assert_not_called()

    def test_failed_publication_rolls_back_prior_runtime(self):
        self.existing()
        (self.target / 'codex.exe').write_bytes(b'old')
        replace = os.replace
        def fail_payload(source, destination):
            if Path(source).name == 'payload':
                raise OSError('synthetic replace failure')
            return replace(source, destination)
        with patch.object(runtime.os, 'replace', side_effect=fail_payload):
            self.assertFalse(self.provision()['ok'])
        self.assertEqual((self.target / 'codex.exe').read_bytes(), b'old')
        self.assertEqual((self.target / 'LICENSE').read_bytes(), LICENSE)
        self.assert_no_temporary_files()

    def test_success_preserves_unrelated_prior_files(self):
        self.existing()
        (self.target / 'codex.exe').write_bytes(b'old')
        (self.target / 'user-note.txt').write_text('keep', encoding='utf-8')
        report = self.provision()
        self.assertTrue(report['ok'])
        previous = Path(report['preserved_previous_runtime'])
        self.assertEqual((previous / 'user-note.txt').read_text(encoding='utf-8'), 'keep')
        self.assertTrue(report['warnings'])

    def test_root_home_relative_and_linked_paths_rejected_before_network(self):
        for destination in (Path(self.target.anchor), Path.home(), Path('relative'), self.target / '..' / 'other'):
            with self.subTest(destination=destination):
                self.assertFalse(runtime.provision_codex_runtime(_destination=destination)['ok'])
                self.assertIsNone(runtime.managed_codex_executable(_destination=destination))
                with self.assertRaises(RuntimeError):
                    with runtime.verified_runtime('custom.exe', _destination=destination):
                        self.fail('Invalid test destination was accepted')
        self.transport.assert_not_called()
        with patch.object(runtime, 'check_write_path', side_effect=ValueError('linked')):
            self.assertFalse(self.provision()['ok'])
            self.assertIsNone(runtime.managed_codex_executable(_destination=self.target))
        self.transport.assert_not_called()

    def test_real_hardlink_is_rejected(self):
        self.existing()
        os.link(self.target / 'codex.exe', Path(self.folder.name) / 'alias.exe')
        self.assertIsNone(runtime.managed_codex_executable(_destination=self.target))
        self.assertFalse(self.provision()['ok'])
        self.transport.assert_not_called()

    def test_nonofficial_or_insecure_redirect_is_rejected(self):
        self.transport.side_effect = lambda url: Response(self.responses[url], 'http://github.com/unsafe')
        self.assertFalse(self.provision()['ok'])
        self.assert_no_temporary_files()
        handler = runtime._OfficialRedirects()
        for url in ('http://github.com/unsafe', 'https://attacker.example/file',
                    'https://user:secret@github.com/file'):
            with self.subTest(url=url), self.assertRaises(runtime._ProvisionError):
                handler.redirect_request(None, None, 302, 'redirect', {}, url)

    def test_custom_executable_passes_through_without_filesystem_or_network_use(self):
        with patch.object(runtime, '_held_binary') as held:
            with runtime.verified_runtime('custom-codex.exe', _destination=self.target) as executable:
                self.assertEqual(executable, 'custom-codex.exe')
            held.assert_not_called()
        self.transport.assert_not_called()

    def test_guard_preserves_caller_errors_and_verifies_notices(self):
        self.existing()
        exe = str(self.target / 'codex.exe')
        with self.assertRaisesRegex(OSError, 'caller failure'):
            with runtime.verified_runtime(exe, _destination=self.target):
                raise OSError('caller failure')
        (self.target / 'NOTICE').write_bytes(b'changed')
        with self.assertRaises(RuntimeError):
            with runtime.verified_runtime(exe, _destination=self.target):
                self.fail('Invalid notice was accepted')

    @unittest.skipUnless(os.name == 'nt', 'Windows share-mode guarantee')
    def test_windows_held_handle_denies_write_and_replacement_until_exit(self):
        self.existing()
        exe = self.target / 'codex.exe'
        replacement = Path(self.folder.name) / 'replacement.exe'
        replacement.write_bytes(EXE)
        with runtime.verified_runtime(str(exe), _destination=self.target):
            with self.assertRaises(PermissionError):
                os.replace(replacement, exe)
            with self.assertRaises(PermissionError):
                with exe.open('wb'):
                    self.fail('Managed runtime was writable while held')
        os.replace(replacement, exe)
        self.assertEqual(exe.read_bytes(), EXE)


if __name__ == '__main__':
    unittest.main()
