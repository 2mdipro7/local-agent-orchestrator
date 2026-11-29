"""Connection and UI checks without inference or real profile changes."""
from pathlib import Path
import subprocess
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from agenthub.core import Hub
from agenthub.diagnostics import executable_version, snapshot
from agenthub.gui import App
from test_core import FakeProvider


class DiagnosticTests(unittest.TestCase):
    def test_version_timeout_and_nonzero_are_unknown(self):
        with patch('agenthub.diagnostics.subprocess.run', side_effect=subprocess.TimeoutExpired('fixture', 4)):
            self.assertIsNone(executable_version('fixture'))
        with patch('agenthub.diagnostics.subprocess.run', return_value=subprocess.CompletedProcess([], 1, b'error')):
            self.assertIsNone(executable_version('fixture'))

    def test_listing_is_not_authentication_and_unsupported_codex_is_visible(self):
        with tempfile.TemporaryDirectory() as folder:
            hub = Hub(Path(folder)/'data', provider_factory=FakeProvider)
            hub.providers._executable = lambda *_: 'fixture.exe'
            with patch('agenthub.diagnostics.executable_version', return_value='codex-cli unknown'):
                report = snapshot(hub)
            codex = next(r for r in report['providers'] if r['provider'] == 'codex')
            self.assertFalse(codex['execution_supported'])
            self.assertIn('Not verified', codex['authentication'])
            self.assertEqual(hub.list_tasks(), [])

    def test_advisory_and_preview_widgets_do_not_submit_or_authorize(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        with tempfile.TemporaryDirectory() as folder:
            hub = Hub(Path(folder)/'data', provider_factory=FakeProvider)
            hub.config['discover_host_skills'] = False
            with patch.object(hub, 'hardware_info', return_value={}):
                app = App(hub, master=root)
            try:
                app.models = hub.discover_models()
                before = list(app.models)
                result = hub.recommend_workers()
                app._insight_event('insights:recommendations', result)
                self.assertTrue(app.recommendation_tree.get_children())
                app.recommendation_tree.selection_set('0')
                app.allow_cloud.set(True)
                app._use_recommendation()
                self.assertFalse(app.allow_cloud.get())
                self.assertEqual(hub.list_tasks(), [])
                app._insight_event('insights:performance', hub.performance_report())
                self.assertIn('Unknown', app.performance_text.get('1.0', 'end'))
                app._insight_event('insights:skill_preview', hub.preview_skills('Describe a synthetic inventory procedure.'))
                self.assertIn('No relevant', app.skill_preview_text.get('1.0', 'end'))
                self.assertEqual(app.models, before)
            finally:
                app.close()
                del app, root
                __import__('gc').collect()


if __name__ == '__main__':
    unittest.main()
