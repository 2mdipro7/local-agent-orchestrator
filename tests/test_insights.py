import copy
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agenthub.core import Hub
from agenthub.insights import performance_report, recommend, summarize, usage_values
from agenthub.providers import ProviderManager
from test_core import FakeProvider

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


def job(provider='claude', model='fixture', **changes):
    task = {'id': 'synthetic', 'provider': provider, 'model': model, 'kind': 'text', 'task_profile': 'writing',
            'purpose': 'work', 'status': 'succeeded', 'review_status': 'accepted',
            'created_at': '2026-11-29T11:00:00+00:00', 'started_at': '2026-11-29T11:00:02+00:00',
            'completed_at': '2026-11-29T11:00:12+00:00', 'provider_evidence': {'revision': 1},
            'usage': {}, 'lead_review': {'reviewed_at': '2026-11-29T11:05:12+00:00', 'evidence': {}}}
    task.update(changes)
    return task


class MetricTests(unittest.TestCase):
    def test_legacy_unknown_cost_and_review_effort_not_zero_or_elapsed_time(self):
        report = summarize([job(started_at=None), job(status='failed', review_status='rejected')])
        self.assertEqual(report['completion_rate'], .5)
        self.assertEqual(report['acceptance_rate'], .5)
        self.assertEqual(report['execution_seconds'], {'median': 10, 'samples': 1})
        self.assertEqual(report['total_seconds']['samples'], 2)
        self.assertEqual(report['time_to_review_seconds']['median'], 300)
        self.assertIsNone(report['review_minutes']['total'])
        self.assertEqual(report['reported_costs'], {})

    def test_usage_currency_validation_and_coverage(self):
        entries = [job(usage={'input_tokens': 7, 'output_tokens': 3, 'cost_usd': .2}),
                   job(provider='gemini', usage={'promptTokenCount': 8, 'candidatesTokenCount': 2, 'cost': 5, 'currency': 'EUR'}),
                   job(provider='openai_compatible', usage={'prompt_tokens': 9, 'completion_tokens': 1, 'cost': 99}),
                   job(usage={'input_tokens': True, 'output_tokens': -1, 'cost_usd': float('nan')})]
        report = summarize(entries)
        self.assertEqual(report['input_tokens'], {'total': 24, 'samples': 3})
        self.assertEqual(report['reported_costs'], {'USD': {'total': .2, 'samples': 1}, 'EUR': {'total': 5, 'samples': 1}})
        self.assertEqual(report['cost_samples'], 2)
        self.assertIsNone(usage_values(job(usage={'input_tokens': 10**1000}))['input_tokens'])

    def test_verification_benchmarks_future_and_old_jobs_excluded(self):
        tasks = [job(), job(model_check=True), job(purpose='verification'), job(purpose='benchmark'),
                 job(created_at='2020-01-01T00:00:00+00:00'), job(created_at='2027-01-01T00:00:00+00:00'),
                 job(created_at='invalid'), job(purpose=None, task_profile=None)]
        report = performance_report(tasks, now=NOW)
        self.assertEqual(report['summary']['jobs'], 2)
        self.assertEqual(report['excluded_verification_or_benchmark'], 3)
        self.assertIn('legacy/unknown', [x['task_profile'] for x in report['groups']])

    def test_explicit_review_minutes_and_revisions_only(self):
        one = job(revision_of='parent', lead_review={'reviewed_at': '2026-11-29T11:05:12+00:00', 'evidence': {'review_minutes': 1.25}})
        report = summarize([one, job()])
        self.assertEqual(report['review_minutes'], {'total': 1.25, 'samples': 1})
        self.assertEqual(report['revision_jobs'], 1)


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.models = [{'provider': p, 'id': 'fixture', 'modality': 'text', 'status': 'unverified'} for p in ('claude', 'ollama', 'codex')]
        self.config = {'providers': {p: {'enabled': True} for p in ('claude', 'ollama', 'codex')}}
        self.evidence = {p: {'revision': 1} for p in self.config['providers']}

    def result(self, tasks=None, **options):
        return recommend(self.models, self.config, tasks or [], self.evidence, task_profile='writing', now=NOW, **options)

    def test_privacy_tools_and_cloud_listing_are_hard_filters(self):
        self.assertEqual([x['provider'] for x in self.result()['candidates']], ['ollama'])
        self.assertEqual([x['provider'] for x in self.result(privacy='local_only', allow_cloud=True)['candidates']], ['ollama'])
        blocked = self.result(required_capabilities=['file_edit'], allow_cloud=True)
        self.assertEqual(blocked['candidates'], [])
        self.assertTrue(all('capabilities' in x['reason'] for x in blocked['excluded']))
        self.assertTrue(blocked['advisory_only'])

    def test_unsupported_version_and_ollama_cloud_models_excluded(self):
        self.models[2]['execution_supported'] = False
        self.models[1]['id'] = 'fixture:cloud'
        result = self.result()
        self.assertEqual(result['candidates'], [])
        self.assertTrue(any(x['reason'] == 'Worker execution unsupported' for x in result['excluded']))

    def test_cost_unknown_not_zero_and_mixed_currency_not_ranked(self):
        tasks = [job(usage={'cost_usd': .1}) for _ in range(5)]
        result = self.result(tasks, allow_cloud=True, priority='cost')
        self.assertEqual(result['candidates'][0]['provider'], 'claude')
        self.assertAlmostEqual(result['candidates'][0]['ranking_metric'], .1)
        self.assertFalse(result['candidates'][1]['sufficient_evidence'])
        tasks.append(job(usage={'cost': 1, 'currency': 'EUR'}))
        result = self.result(tasks, allow_cloud=True, priority='cost')
        self.assertFalse(any(x['sufficient_evidence'] for x in result['candidates']))

    def test_speed_needs_accepted_results_and_current_profile_config(self):
        tasks = [job(status='failed', review_status='rejected') for _ in range(5)]
        self.assertFalse(any(x['sufficient_evidence'] for x in self.result(tasks, priority='speed', allow_cloud=True)['candidates']))
        tasks = [job() for _ in range(5)]
        self.assertTrue(self.result(tasks, priority='speed', allow_cloud=True)['candidates'][0]['sufficient_evidence'])
        for task in tasks:
            task['provider_evidence'] = {'revision': 0}
        self.assertFalse(any(x['sufficient_evidence'] for x in self.result(tasks, priority='speed', allow_cloud=True)['candidates']))

    def test_smoke_and_legacy_profile_do_not_rank_and_ties_are_stable(self):
        tasks = [job(model_check=True) for _ in range(5)] + [job(task_profile=None) for _ in range(5)]
        first = self.result(tasks, allow_cloud=True)
        self.models.reverse()
        second = self.result(tasks, allow_cloud=True)
        self.assertEqual(first['candidates'], second['candidates'])
        self.assertFalse(any(x['sufficient_evidence'] for x in first['candidates']))

    def test_provider_cannot_gain_unsupported_image_generation_from_config(self):
        self.config['providers']['ollama']['model_capabilities'] = {'fixture': ['image_generation']}
        result = self.result(required_capabilities=['image_generation'], allow_cloud=True)
        self.assertEqual(result['candidates'], [])

    def test_unreviewed_failures_reduce_reliability(self):
        tasks = [job() for _ in range(5)] + [job(status='failed', review_status='pending') for _ in range(15)]
        result = self.result(tasks, allow_cloud=True)
        ranked = next(r for r in result['candidates'] if r['provider'] == 'claude')
        self.assertEqual(ranked['ranking_metric'][0], .25)

    def test_remote_alias_excluded_from_local_advice(self):
        self.models[1]['remote_backed'] = True
        self.assertFalse(self.result(privacy='local_only')['candidates'])


class HubInsightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.hub = Hub(self.workspace / 'data', provider_factory=FakeProvider)
        self.hub.config['discover_host_skills'] = False

    def submit(self, **kwargs):
        task = self.hub.submit_task('ollama', 'fixture', 'Synthetic arithmetic only', self.workspace, auto_skills=False, **kwargs)
        self.hub._threads[task['id']].join(5)
        return self.hub.get_task(task['id'])

    def test_metadata_only_history_and_honest_timing(self):
        task = self.submit(task_profile='extraction')
        rows, truncated = self.hub._insight_tasks()
        self.assertFalse(truncated)
        self.assertIn('started_at', rows[0])
        self.assertNotIn('prompt', rows[0])
        self.assertNotIn('result_text', rows[0])
        self.assertNotIn('Synthetic arithmetic', str(self.hub.performance_report()))
        self.assertEqual(self.hub.performance_report()['summary']['jobs'], 1)
        self.assertEqual(self.hub.performance_report()['summary']['execution_seconds']['samples'], 1)
        before = len(self.hub.list_tasks())
        self.hub.recommend_workers()
        self.assertEqual(len(self.hub.list_tasks()), before)

    def test_revision_and_review_measurements_validate(self):
        task = self.submit()
        revision = self.submit(revision_of=task['id'])
        self.assertEqual(revision['revision_of'], task['id'])
        with self.assertRaises(ValueError):
            self.submit(revision_of=task['id'], lead_id='another')
        for value in (True, -1, float('nan'), float('inf'), 10081):
            with self.assertRaises(ValueError):
                self.hub.review_task(task['id'], 'desktop-user', 'revision_required', {'summary': 'Inspected', 'review_minutes': value})
        self.hub.review_task(task['id'], 'desktop-user', 'revision_required', {'summary': 'Inspected', 'review_minutes': 2})
        self.assertEqual(self.hub.performance_report()['summary']['review_minutes']['total'], 2)

    def test_updated_cli_file_invalidates_provider_evidence(self):
        executable = self.workspace / 'worker.exe'
        executable.write_bytes(b'first')
        self.hub.config['providers']['claude']['executable'] = str(executable)
        old = self.hub._provider_evidence('claude')
        executable.write_bytes(b'updated executable')
        self.assertNotEqual(old, self.hub._provider_evidence('claude'))


class StorePathTests(unittest.TestCase):
    @unittest.skipUnless(__import__('os').name == 'nt', 'Windows Store paths')
    def test_only_missing_managed_codex_path_uses_registered_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            current = root / 'current.exe'
            current.write_bytes(b'fixture')
            old = root / 'WindowsApps/OpenAI.Codex_old/app/resources/codex.exe'
            manager = ProviderManager({}, lambda _: None)
            with patch.dict('os.environ', {'ProgramFiles': str(root)}), patch('agenthub.codex_runtime.managed_codex_executable', return_value=None), patch.object(manager, '_codex_app_executable', return_value=str(current)) as query:
                self.assertEqual(manager._executable('codex', {'executable': str(old)}), str(current))
                self.assertEqual(manager._executable('codex', {'executable': str(old)}), str(current))
                query.assert_called_once()
                self.assertIsNone(manager._executable('codex', {'executable': str(root / 'custom/missing.exe')}))
                query.assert_called_once()


if __name__ == '__main__':
    unittest.main()
