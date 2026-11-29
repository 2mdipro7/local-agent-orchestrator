"""Native views for diagnostics, advisory routing and observed performance."""
import threading
import tkinter as tk
from tkinter import ttk

from .insights import PROFILES


def shown(value, suffix=''):
    return 'Unknown' if value is None else f'{value:,.2f}{suffix}'


class InsightsUI:
    def _insights_views(self):
        self.insight_busy = set()
        self.diagnostic_rows = []
        self.recommendation_rows = []
        page = self.pages['Diagnostics']
        self._heading(page, 'Check provider connections', 'Installation, model listing and successful execution are separate checks. Refreshing never starts a model task.')
        ttk.Button(page, text='Refresh diagnostics', command=self._refresh_diagnostics).pack(anchor='w')
        ttk.Button(page, text='Set up Codex worker runtime (129 MB download)', command=self._setup_codex_runtime).pack(anchor='w', pady=5)
        self.diagnostic_tree = self._tree(page, [('provider', 'Provider', 130), ('version', 'CLI version', 230),
            ('discovery', 'Discovery', 110), ('models', 'Listed', 65), ('worker', 'Worker support', 145), ('success', 'Last successful task', 210)], height=7)
        self.diagnostic_tree.bind('<<TreeviewSelect>>', self._diagnostic_selected)
        self.diagnostic_text = self._text(page, height=7, editable=False)
        self._put(self.diagnostic_text, 'Choose Refresh diagnostics. No credentials or prompt content will be displayed.')
        page = self.pages['Insights']
        notebook = ttk.Notebook(page)
        notebook.pack(fill='both', expand=True)
        recommendation = ttk.Frame(notebook, padding=12)
        performance = ttk.Frame(notebook, padding=12)
        notebook.add(recommendation, text='Worker recommendations')
        notebook.add(performance, text='Observed performance')
        self._heading(recommendation, 'Choose with evidence', 'Advice uses capability, privacy and comparable work history. Unknown costs and small samples are shown explicitly. Selecting a recommendation does not run it.')
        row = ttk.Frame(recommendation)
        row.pack(fill='x')
        self.recommend_profile = tk.StringVar(value='general')
        self.recommend_priority = tk.StringVar(value='reliability')
        self.recommend_privacy = tk.StringVar(value='any')
        self.recommend_cloud = tk.BooleanVar(value=False)
        for label, variable, values in (('Task profile', self.recommend_profile, PROFILES),
                                        ('Priority', self.recommend_priority, ('reliability', 'speed', 'cost')),
                                        ('Privacy', self.recommend_privacy, ('any', 'local_only'))):
            ttk.Label(row, text=label).pack(side='left', padx=(0, 5))
            ttk.Combobox(row, textvariable=variable, values=values, state='readonly', width=14).pack(side='left', padx=(0, 10))
        ttk.Checkbutton(recommendation, text='Include cloud candidates in advice (execution still requires authorization)', variable=self.recommend_cloud).pack(anchor='w', pady=7)
        actions = ttk.Frame(recommendation)
        actions.pack(fill='x')
        ttk.Button(actions, text='Recommend text workers', command=self._refresh_recommendations).pack(side='left', padx=(0, 8))
        ttk.Button(actions, text='Use selected in task form', command=self._use_recommendation).pack(side='left')
        self.recommendation_tree = self._tree(recommendation, [('provider', 'Provider', 120), ('model', 'Model', 340),
            ('evidence', 'Comparable jobs', 120), ('basis', 'Ranking evidence', 250)], height=6)
        self.recommendation_tree.bind('<<TreeviewSelect>>', self._recommendation_selected)
        self.recommendation_text = self._text(recommendation, height=6, editable=False)
        self._put(self.recommendation_text, 'Recommendations require current provider discovery. No work is submitted by this view.')
        self._heading(performance, 'Observed work performance', 'Last 30 days. Verification and benchmark jobs are excluded. Different tasks are not a controlled comparison; this view does not claim time saved.')
        ttk.Button(performance, text='Refresh performance', command=self._refresh_performance).pack(anchor='w')
        self.performance_text = self._text(performance, height=6, editable=False)
        self.performance_tree = self._tree(performance, [('provider', 'Provider / profile', 200), ('model', 'Model', 290),
            ('jobs', 'Jobs', 55), ('accepted', 'Accepted / reviewed', 140), ('duration', 'Median execution', 150), ('cost', 'Cost coverage', 110)], height=8)

    def _insight_job(self, kind, operation):
        if kind in self.insight_busy:
            return
        self.insight_busy.add(kind)
        self.status.set('Reading ' + kind + '… Other views remain available.')
        def run():
            try:
                result = operation()
                self.events.put(('insights:' + kind, result))
            except Exception as exc:
                message = str(exc)[:400] if isinstance(exc, ValueError) else 'Check provider settings and try again.'
                self.events.put(('insights:error', {'kind': kind, 'message': message}))
        threading.Thread(target=run, daemon=True, name='insights-' + kind).start()

    def _refresh_diagnostics(self):
        self._insight_job('diagnostics', self.hub.diagnose_providers)

    def _setup_codex_runtime(self):
        from .codex_runtime import provision_codex_runtime
        self._insight_job('runtime_setup', provision_codex_runtime)

    def _refresh_performance(self):
        self._insight_job('performance', self.hub.performance_report)

    def _refresh_recommendations(self):
        options = {'task_profile': self.recommend_profile.get(), 'priority': self.recommend_priority.get(),
                   'privacy': self.recommend_privacy.get(), 'allow_cloud': self.recommend_cloud.get()}
        self._insight_job('recommendations', lambda: self.hub.recommend_workers(**options))

    def _preview_task_skills(self):
        prompt = self.prompt.get('1.0', 'end-1c').strip()
        self._insight_job('skill_preview', lambda: self.hub.preview_skills(prompt))

    def _insight_event(self, event, payload):
        kind = event.split(':', 1)[1]
        self.insight_busy.discard(payload.get('kind') if kind == 'error' else kind)
        if kind == 'error':
            self._warning('Could not read ' + payload['kind'], payload['message'])
            self.status.set('Check the reported issue and retry.')
            return
        if kind == 'runtime_setup':
            self._put(self.diagnostic_text, ('Compatible Codex worker runtime ready: ' + payload['executable']
                if payload['ok'] else payload['error']) + '\n' + '\n'.join(payload.get('warnings', [])) +
                '\nCodex Desktop is unchanged. Existing Codex sign-in is required. Refresh diagnostics and models next.')
        elif kind == 'diagnostics':
            self.diagnostic_rows = payload['providers']
            self.diagnostic_tree.delete(*self.diagnostic_tree.get_children())
            for i, item in enumerate(self.diagnostic_rows):
                support = 'Supported adapter' if item['execution_supported'] is True else 'Unsupported' if item['execution_supported'] is False else 'Not verified'
                self.diagnostic_tree.insert('', 'end', iid=str(i), values=(item['provider'], item['version'] or 'Not reported',
                    item['discovery'], item['model_count'], support, item['last_success'].get('completed_at') or 'None recorded'))
            self._put(self.diagnostic_text, f"Orchestrator {payload['orchestrator_version']} · checked {payload['checked_at']}\nSelect a provider for its path, issue and next step.\n" + payload['history_scope'])
        elif kind == 'recommendations':
            self.recommendation_profile = payload['task_profile']
            self.recommendation_rows = payload['candidates']
            self.recommendation_tree.delete(*self.recommendation_tree.get_children())
            for i, item in enumerate(self.recommendation_rows):
                self.recommendation_tree.insert('', 'end', iid=str(i), values=(item['provider'], item['model'], item['history']['jobs'],
                    'Observed ' + payload['priority'] if item['sufficient_evidence'] else 'Insufficient evidence'))
            lines = [payload['notice'], 'Excluded candidates:']
            lines += [f"{x['provider']} / {x['model'] or '(no model)'}: {x['reason']}" for x in payload['excluded'][:30]]
            if len(payload['excluded']) > 30:
                lines.append(f"{len(payload['excluded'])-30} additional exclusions; full report available through MCP.")
            self._put(self.recommendation_text, '\n'.join(lines))
        elif kind == 'performance':
            value = payload['summary']
            completion = None if value['completion_rate'] is None else 100 * value['completion_rate']
            review = value['review_minutes']
            costs = '; '.join(f"{currency} {amount['total']:.4f}" for currency, amount in value['reported_costs'].items()) or 'Unknown'
            self._put(self.performance_text,
                f"Work jobs: {value['jobs']} · completion: {shown(completion, '%')} · states: {value['states']}\n"
                f"Reviews: {value['reviews']} · explicitly linked revisions: {value['revision_jobs']}\n"
                f"Median queue: {shown(value['queue_seconds']['median'], ' s')} ({value['queue_seconds']['samples']} samples) · execution: {shown(value['execution_seconds']['median'], ' s')} ({value['execution_seconds']['samples']} samples)\n"
                f"Recorded review effort: {shown(review['total'], ' min')} ({review['samples']}/{value['reviewed_jobs']} reviewed jobs) · elapsed time to review: {shown(value['time_to_review_seconds']['median'], ' s')}\n"
                f"Provider-reported cost: {costs} ({value['cost_samples']}/{value['jobs']} jobs); missing cost is unknown.\n"
                f"Excluded verification/benchmarks: {payload['excluded_verification_or_benchmark']} · history truncated: {payload['history_truncated']}\n"
                'Legacy jobs without start timestamps have no execution/queue split. Costs are reports, not invoices.')
            self.performance_tree.delete(*self.performance_tree.get_children())
            for i, item in enumerate(payload['groups']):
                self.performance_tree.insert('', 'end', iid=str(i), values=(item['provider'] + ' / ' + item['task_profile'], item['model'], item['jobs'],
                    f"{item['reviews'].get('accepted',0)} / {item['reviewed_jobs']}", shown(item['execution_seconds']['median'], ' s'), f"{item['cost_samples']} / {item['jobs']}"))
        elif kind == 'skill_preview':
            lines = [payload['notice'], 'Automatic matching: ' + ('on' if payload['automatic_enabled'] else 'off')]
            if self.assigned_skills:
                lines.append('Explicit skills are assigned and will override these automatic candidates.')
            lines += [item['name'] + ': ' + item['reason'] for item in payload['candidates']]
            if not payload['candidates']:
                lines.append('No relevant metadata matches. You can select a skill explicitly.')
            self._put(self.skill_preview_text, '\n'.join(lines))
        self.status.set(kind.replace('_', ' ').capitalize() + ' updated. No task submitted.')

    def _diagnostic_selected(self, _event=None):
        selected = self.diagnostic_tree.selection()
        if not selected:
            return
        item = self.diagnostic_rows[int(selected[0])]
        self._put(self.diagnostic_text, '\n'.join([
            item['provider'], 'Resolved executable: ' + (item['executable'] or 'Not found / not a CLI'),
            'Saved executable: ' + (item['configured_executable'] or 'Automatic discovery'),
            'Account: ' + item['authentication'], *item['issues'], 'Next step: ' + item['action']]))

    def _recommendation_selected(self, _event=None):
        selected = self.recommendation_tree.selection()
        if selected:
            item = self.recommendation_rows[int(selected[0])]
            self._put(self.recommendation_text, '\n'.join(item['reasons'] + item['uncertainties'] +
                ['Last comparable work: ' + (item['last_work_at'] or 'None'), 'No task has been submitted.']))

    def _use_recommendation(self):
        selected = self.recommendation_tree.selection()
        if not selected:
            return self._warning('Choose a recommendation', 'Select a worker before using it in the task form.')
        item = self.recommendation_rows[int(selected[0])]
        if not any(m.get('provider') == item['provider'] and m.get('id') == item['model'] for m in self.models):
            self.models.append({'provider': item['provider'], 'id': item['model'], 'modality': 'text', 'status': 'unverified'})
        self.provider.set(item['provider'])
        self._display_models(update_summary=False)
        self.model.set(item['model'])
        self.kind.set('text')
        self.task_profile.set(self.recommendation_profile)
        self.allow_cloud.set(False)
        self.notebook.select(self.page_tabs['Run task'])
        self.status.set('Worker selected. Review the task and authorize execution separately.')
