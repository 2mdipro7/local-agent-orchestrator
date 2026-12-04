import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from agenthub.command_install import MANIFEST, command_targets, install_command, register_default_commands


class CommandInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / 'profile'
        self.home.mkdir()
        self.payload = self.base / 'payload.md'
        self.payload.write_bytes(b'---\nname: orchestrator\n---\nFixture version one\n')
        self.target = self.home / '.codex/skills/orchestrator'

    def install(self, target=None):
        return install_command(target or self.target, payload=self.payload, home=self.home)

    def register(self, **kwargs):
        return register_default_commands(home=self.home, environ=kwargs.pop('environ', {}),
                                         detailed=True, payload=self.payload, **kwargs)

    def test_fresh_repeat_and_plugin_preservation(self):
        plugin = self.home / '.claude/plugins/local-agent-workflow/plugin.json'
        plugin.parent.mkdir(parents=True)
        plugin.write_bytes(b'unchanged plugin')
        results = self.register()
        self.assertEqual([x['status'] for x in results], ['installed'] * 3)
        before = {}
        for item in results:
            folder = Path(item['path'])
            self.assertEqual((folder / 'SKILL.md').read_bytes(), self.payload.read_bytes())
            record = json.loads((folder / MANIFEST).read_text())
            self.assertEqual(record['files']['SKILL.md'], hashlib.sha256(self.payload.read_bytes()).hexdigest())
            before[folder] = (folder / MANIFEST).read_bytes()
        self.assertEqual([x['status'] for x in self.register()], ['already installed'] * 3)
        for folder, manifest in before.items():
            self.assertEqual((folder / MANIFEST).read_bytes(), manifest)
            self.assertEqual(set(p.name for p in folder.iterdir()), {'SKILL.md', MANIFEST})
        self.assertEqual(plugin.read_bytes(), b'unchanged plugin')
        self.assertFalse((self.home / '.agents').exists())

    def test_managed_upgrade_keeps_backup_and_extras(self):
        self.install()
        old = self.payload.read_bytes()
        extra = self.target / 'user-notes.txt'
        extra.write_bytes(b'keep me')
        self.payload.write_bytes(b'new version')
        result = self.install()
        self.assertEqual(result['status'], 'updated')
        self.assertEqual(Path(result['backup']).read_bytes(), old)
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), b'new version')
        self.assertEqual(extra.read_bytes(), b'keep me')
        self.payload.write_bytes(b'third version')
        self.install()
        self.assertEqual(len(list(self.target.glob('SKILL.md.lao-backup-*'))), 2)

    def test_edited_managed_skill_is_never_overwritten(self):
        self.install()
        skill = self.target / 'SKILL.md'
        skill.write_bytes(b'user edits')
        manifest = (self.target / MANIFEST).read_bytes()
        self.payload.write_bytes(b'new version')
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(skill.read_bytes(), b'user edits')
        self.assertEqual((self.target / MANIFEST).read_bytes(), manifest)
        self.assertFalse(list(self.target.glob('*backup*')))

    def test_identical_unmanaged_skill_does_not_claim_extras(self):
        self.target.mkdir(parents=True)
        (self.target / 'SKILL.md').write_bytes(self.payload.read_bytes())
        (self.target / 'notes').write_bytes(b'user content')
        self.assertEqual(self.install()['status'], 'already installed')
        self.assertFalse((self.target / MANIFEST).exists())
        self.payload.write_bytes(b'upgrade')
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual((self.target / 'notes').read_bytes(), b'user content')

    def test_unrelated_skill_or_folder_is_preserved(self):
        self.target.mkdir(parents=True)
        extra = self.target / 'notes'
        extra.write_bytes(b'user content')
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse((self.target / 'SKILL.md').exists())
        (self.target / 'SKILL.md').write_bytes(b'unrelated skill')
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), b'unrelated skill')
        self.assertFalse((self.target / MANIFEST).exists())

    def test_invalid_or_tampered_manifest_refused(self):
        self.install()
        self.payload.write_bytes(b'upgrade')
        path = self.target / MANIFEST
        for raw in (b'not json', b'[]', b'{"owner":"somebody else"}', b'{}'):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    self.install()
                self.assertEqual(path.read_bytes(), raw)
                self.assertNotEqual((self.target / 'SKILL.md').read_bytes(), b'upgrade')

    def test_missing_empty_or_oversize_payload_has_no_side_effect(self):
        for data in (None, b'', b'x' * (1024 * 1024 + 1)):
            with self.subTest(size=None if data is None else len(data)):
                if data is None:
                    self.payload.unlink()
                else:
                    self.payload.write_bytes(data)
                result = self.register()
                self.assertEqual([x['status'] for x in result], ['unchanged'] * 3)
                self.assertFalse((self.home / '.codex').exists())

    def test_custom_codex_home_and_no_machine_paths(self):
        custom = self.base / 'custom codex'
        result = self.register(environ={'CODEX_HOME': str(custom)})
        self.assertEqual(Path(result[0]['path']), custom / 'skills/orchestrator')
        self.assertTrue((custom / 'skills/orchestrator/SKILL.md').is_file())
        self.assertFalse((self.home / '.codex').exists())

    def test_unsafe_codex_home_is_partial_and_does_not_write(self):
        for root in (self.home, Path(self.home.anchor), Path('relative-codex'), self.home / '..'):
            with self.subTest(root=root):
                result = self.register(environ={'CODEX_HOME': str(root)})
                self.assertEqual(result[0]['status'], 'unchanged')
                self.assertIn(result[1]['status'], ('installed', 'already installed'))
                self.assertIn(result[2]['status'], ('installed', 'already installed'))
        self.assertFalse((self.home / 'skills').exists())
        self.assertFalse((self.base / 'skills').exists())

    def test_home_and_root_destination_refused(self):
        for target in (self.home, Path(self.home.anchor)):
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.install(target)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_one_conflict_does_not_block_other_hosts_and_is_sanitized(self):
        self.target.mkdir(parents=True)
        skill = self.target / 'SKILL.md'
        skill.write_bytes(b'private secret user skill')
        result = self.register()
        self.assertEqual([x['status'] for x in result], ['unchanged', 'installed', 'installed'])
        self.assertNotIn('secret', json.dumps(result))
        self.assertEqual(skill.read_bytes(), b'private secret user skill')

    def test_permission_error_does_not_leak_exception_text(self):
        from agenthub import command_install
        real = command_install.install_command
        def fail_codex(path, **kwargs):
            if Path(path) == self.target:
                raise PermissionError('private secret error')
            return real(path, **kwargs)
        with mock.patch.object(command_install, 'install_command', side_effect=fail_codex):
            result = self.register()
        self.assertEqual([x['status'] for x in result], ['needs attention', 'installed', 'installed'])
        self.assertIsNone(result[0]['changed'])
        self.assertNotIn('secret', json.dumps(result))

    def test_file_creation_race_preserves_competing_file(self):
        real_link = os.link
        def race(source, destination):
            if Path(destination).name == 'SKILL.md':
                Path(destination).write_bytes(b'concurrent user file')
            return real_link(source, destination)
        with mock.patch('agenthub.command_install.os.link', side_effect=race):
            with self.assertRaises(FileExistsError):
                self.install()
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), b'concurrent user file')
        self.assertFalse((self.target / MANIFEST).exists())
        self.assertFalse(list(self.target.glob('.lao-command-*')))

    def test_failed_upgrade_manifest_restores_skill(self):
        self.install()
        old = (self.target / 'SKILL.md').read_bytes()
        manifest = (self.target / MANIFEST).read_bytes()
        self.payload.write_bytes(b'upgrade')
        from agenthub import command_install
        real = command_install.atomic_write
        def fail_manifest(path, **kwargs):
            if path.name == MANIFEST:
                raise PermissionError('fixture')
            return real(path, **kwargs)
        with mock.patch.object(command_install, 'atomic_write', side_effect=fail_manifest):
            with self.assertRaises(PermissionError):
                self.install()
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), old)
        self.assertEqual((self.target / MANIFEST).read_bytes(), manifest)
        self.assertEqual(len(list(self.target.glob('*backup*'))), 1)

    def test_upgrade_detects_edit_while_backup_is_written(self):
        self.install()
        self.payload.write_bytes(b'upgrade')
        from agenthub import command_install
        real = command_install._create_file
        def edit_during_backup(path, data):
            real(path, data)
            if '.lao-backup-' in path.name:
                (self.target / 'SKILL.md').write_bytes(b'concurrent user edit')
        with mock.patch.object(command_install, '_create_file', side_effect=edit_during_backup):
            with self.assertRaises(ValueError):
                self.install()
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), b'concurrent user edit')

    def test_install_to_copies_command_docs_and_account_archive(self):
        from agenthub.install import install_to
        resource = self.base / 'bundle/resources'
        (resource / 'docs').mkdir(parents=True)
        (resource / 'docs/COMMANDS.md').write_bytes(b'command guide')
        (resource / 'Orchestrator-Skill.zip').write_bytes(b'fixture archive bytes')
        app, worker = self.base / 'app.exe', self.base / 'worker.exe'
        app.write_bytes(b'fixture app')
        worker.write_bytes(b'fixture worker')
        with mock.patch('agenthub.install.sys._MEIPASS', str(resource.parent), create=True):
            destination = install_to(self.base / 'installed-app', payload_app=app,
                                     payload_worker=worker, register=False)
        self.assertEqual((destination / 'docs/COMMANDS.md').read_bytes(), b'command guide')
        self.assertEqual((destination / 'Orchestrator-Skill.zip').read_bytes(), b'fixture archive bytes')

    def test_hardlinked_skill_refused_even_when_identical(self):
        self.target.mkdir(parents=True)
        os.link(self.payload, self.target / 'SKILL.md')
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(self.payload.read_bytes(), (self.target / 'SKILL.md').read_bytes())
        self.assertFalse((self.target / MANIFEST).exists())

    def test_symlink_destination_refused(self):
        outside = self.base / 'outside'
        outside.mkdir()
        alias = self.home / '.codex'
        try:
            alias.symlink_to(outside, target_is_directory=True)
        except OSError as exc:
            self.skipTest('Symlink creation unavailable: ' + str(exc.winerror if hasattr(exc, 'winerror') else exc.errno))
        self.addCleanup(alias.unlink)
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipUnless(os.name == 'nt', 'Windows junction fixture')
    def test_junction_destination_refused(self):
        outside = self.base / 'outside'
        outside.mkdir()
        alias = self.home / '.codex'
        result = subprocess.run([os.environ.get('COMSPEC', 'cmd.exe'), '/c', 'mklink', '/J', str(alias), str(outside)],
                                capture_output=True, text=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.addCleanup(alias.rmdir)
        with self.assertRaises(ValueError):
            self.install()
        self.assertEqual(list(outside.iterdir()), [])

    def test_legacy_notes_and_target_names(self):
        self.assertEqual([x['id'] for x in command_targets(self.home, {})], ['codex', 'claude-code', 'antigravity'])
        notes = register_default_commands(home=self.home, environ={}, payload=self.payload)
        self.assertEqual(len(notes), 3)
        self.assertTrue(all(isinstance(note, str) for note in notes))

    def test_default_payload_is_loaded_relative_to_module(self):
        from agenthub import command_install
        source = Path(command_install.__file__).parent / 'assets/skills/orchestrator/SKILL.md'
        self.assertTrue(source.is_file(), 'The standalone skill must be packaged with the module')
        result = install_command(self.target, home=self.home)
        self.assertEqual(result['status'], 'installed')
        self.assertEqual((self.target / 'SKILL.md').read_bytes(), source.read_bytes())


if __name__ == '__main__':
    unittest.main()
