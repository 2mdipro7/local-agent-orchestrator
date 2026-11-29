"""Local, content-free metrics and advisory routing over observed job history.

No model calls, inferred prices, quality claims, authorization or job submission.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
import math
from statistics import median

PROFILES = ('general', 'writing', 'coding', 'extraction', 'review')
PURPOSES = ('work', 'verification', 'benchmark')
CAPABILITIES = ('text', 'image_input', 'image_generation', 'file_edit', 'shell', 'browser', 'delegation')
TERMINAL = ('succeeded', 'failed', 'cancelled')


def number(value):
    try:
        return float(value) if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None
    except OverflowError:
        return None


def timestamp(value):
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return stamp if stamp.tzinfo is not None else None
    except (AttributeError, ValueError, TypeError):
        return None


def seconds(start, end):
    left, right = timestamp(start), timestamp(end)
    return (right - left).total_seconds() if left and right and right >= left else None


def usage_values(task):
    """Normalize only named documented counters; absent values are not zeros."""
    usage = task.get('usage')
    if not isinstance(usage, dict):
        usage = {}
    provider = task.get('provider')
    fields = {'ollama': ('prompt_eval_count', 'eval_count'),
              'gemini': ('promptTokenCount', 'candidatesTokenCount'),
              'claude': ('input_tokens', 'output_tokens'),
              'codex': ('input_tokens', 'output_tokens')}.get(provider, ('prompt_tokens', 'completion_tokens'))
    incoming, outgoing = (number(usage.get(key)) for key in fields)
    cost, currency = None, None
    for key in ('total_cost_usd', 'cost_usd'):
        if number(usage.get(key)) is not None:
            cost, currency = number(usage[key]), 'USD'
            break
    if cost is None and number(usage.get('cost')) is not None:
        unit = usage.get('currency')
        if isinstance(unit, str) and len(unit) == 3 and unit.isascii() and unit.isalpha() and unit.isupper():
            cost, currency = number(usage['cost']), unit
    return {'input_tokens': incoming, 'output_tokens': outgoing, 'cost': cost, 'currency': currency}


def summarize(tasks):
    counts = Counter(t.get('status', 'unknown') for t in tasks)
    terminal = [t for t in tasks if t.get('status') in TERMINAL]
    reviews = Counter(t.get('review_status', 'pending') for t in terminal)
    reviewed = sum(reviews[k] for k in ('accepted', 'revision_required', 'rejected'))
    durations = {'queue_seconds': [], 'execution_seconds': [], 'total_seconds': [], 'time_to_review_seconds': []}
    review_minutes, costs, cost_count = [], {}, 0
    input_tokens, output_tokens = [], []
    for task in tasks:
        for key, start, end in (
            ('queue_seconds', task.get('created_at'), task.get('started_at')),
            ('execution_seconds', task.get('started_at'), task.get('completed_at')),
            ('total_seconds', task.get('created_at'), task.get('completed_at')),
            ('time_to_review_seconds', task.get('completed_at'), task.get('lead_review', {}).get('reviewed_at'))):
            value = seconds(start, end)
            if value is not None:
                durations[key].append(value)
        minutes = number(task.get('lead_review', {}).get('evidence', {}).get('review_minutes'))
        if minutes is not None:
            review_minutes.append(minutes)
        values = usage_values(task)
        if values['input_tokens'] is not None:
            input_tokens.append(values['input_tokens'])
        if values['output_tokens'] is not None:
            output_tokens.append(values['output_tokens'])
        if values['cost'] is not None:
            cost_count += 1
            unit = values['currency']
            entry = costs.setdefault(unit, {'total': 0, 'samples': 0})
            entry['total'] += values['cost']
            entry['samples'] += 1
    return {'jobs': len(tasks), 'terminal_jobs': len(terminal), 'states': dict(counts),
            'completion_rate': counts['succeeded'] / len(terminal) if terminal else None,
            'reviews': dict(reviews), 'reviewed_jobs': reviewed,
            'acceptance_rate': reviews['accepted'] / reviewed if reviewed else None,
            **{key: {'median': median(values) if values else None, 'samples': len(values)} for key, values in durations.items()},
            'review_minutes': {'total': sum(review_minutes) if review_minutes else None, 'samples': len(review_minutes)},
            'revision_jobs': sum(bool(t.get('revision_of')) for t in tasks),
            'reported_costs': costs, 'cost_samples': cost_count,
            'input_tokens': {'total': sum(input_tokens) if input_tokens else None, 'samples': len(input_tokens)},
            'output_tokens': {'total': sum(output_tokens) if output_tokens else None, 'samples': len(output_tokens)}}


def performance_report(tasks, *, days=30, now=None):
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError('History window must be 1–365 days')
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    recent = [t for t in tasks if (stamp := timestamp(t.get('created_at'))) and cutoff <= stamp <= now]
    work = [t for t in recent if not t.get('model_check') and t.get('purpose') in (None, 'work')]
    groups = {}
    for task in work:
        key = (task.get('provider', ''), task.get('model', ''), task.get('task_profile') or 'legacy/unknown')
        groups.setdefault(key, []).append(task)
    return {'window_days': days, 'generated_at': now.isoformat(), 'jobs_in_window': len(recent),
            'excluded_verification_or_benchmark': len(recent) - len(work),
            'summary': summarize(work), 'groups': [
                {'provider': key[0], 'model': key[1], 'task_profile': key[2], **summarize(values)}
                for key, values in sorted(groups.items())],
            'notes': ['Observed work history; completion is not acceptance.',
                      'Missing start times, review effort and costs remain unknown; coverage is shown.',
                      'Time to review is elapsed time, not human effort. Costs are provider reports, not billing invoices.',
                      'Different tasks and small samples do not establish a best model or time saved.']}


def recommend(models, config, tasks, evidence, *, task_kind='text', task_profile='general', privacy='any',
              priority='reliability', required_capabilities=None, allow_cloud=False, limit=5, now=None):
    if task_kind not in ('text', 'image') or task_profile not in PROFILES:
        raise ValueError('Choose a supported task kind and profile')
    if privacy not in ('any', 'local_only') or priority not in ('reliability', 'speed', 'cost'):
        raise ValueError('Choose a supported privacy policy and priority')
    if type(allow_cloud) is not bool or type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError('Invalid recommendation consent or limit')
    required = [] if required_capabilities is None else required_capabilities
    if not isinstance(required, list) or any(x not in CAPABILITIES for x in required):
        raise ValueError('Unknown required capability')
    required = set(required) | {'text' if task_kind == 'text' else 'image_generation'}
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=30)
    candidates, excluded, seen = [], [], set()
    from .core import local_url
    for model in models:
        provider, mid = model.get('provider'), model.get('id')
        if (provider, mid) in seen:
            continue
        seen.add((provider, mid))
        cfg = config.get('providers', {}).get(provider, {})
        reason = None
        local = provider in ('ollama', 'lmstudio') or (provider == 'openai_compatible' and local_url(cfg.get('base_url', '')))
        if provider == 'ollama' and (model.get('remote_backed') or isinstance(mid, str) and (mid.lower().endswith('-cloud') or ':cloud' in mid.lower())):
            local = False
        capabilities = set(model.get('capabilities', [])) & {'text', 'image_input', 'image_generation'}
        if 'text' in str(model.get('modality', '')):
            capabilities.add('text')
        if 'image input' in str(model.get('modality', '')):
            capabilities.add('image_input')
        declared = cfg.get('model_capabilities', {}).get(mid, [])
        capabilities.update(set(declared) & {'text', 'image_input', 'image_generation'})
        if provider in ('claude', 'codex', 'antigravity'):
            capabilities &= {'text'}
        elif provider in ('ollama', 'lmstudio'):
            capabilities &= {'text', 'image_input'}
        if not cfg.get('enabled'):
            reason = 'Provider disabled'
        elif provider == 'opencode' or model.get('execution_supported') is False:
            reason = model.get('compatibility_reason') or 'Worker execution unsupported'
        elif not mid or model.get('status') not in ('available', 'unverified'):
            reason = 'Provider unavailable or discovery-only'
        elif (privacy == 'local_only' or not allow_cloud) and not local:
            reason = 'Local-only policy' if privacy == 'local_only' else 'Cloud candidates not enabled for this recommendation'
        elif not required <= capabilities:
            reason = 'Unsupported or unverified capabilities: ' + ', '.join(sorted(required - capabilities))
        if reason:
            excluded.append({'provider': provider, 'model': mid, 'reason': reason})
            continue
        history = [t for t in tasks if t.get('provider') == provider and t.get('model') == mid
                   and t.get('kind') == task_kind and t.get('task_profile') == task_profile
                   and t.get('purpose') == 'work' and not t.get('model_check')
                   and t.get('provider_evidence') == evidence.get(provider)
                   and (stamp := timestamp(t.get('created_at'))) and cutoff <= stamp <= now]
        stats = summarize(history)
        sufficient = False
        metric = None
        if priority == 'reliability':
            sufficient = stats['terminal_jobs'] >= 5 and stats['reviewed_jobs'] >= 5
            # Unreviewed failures must not disappear from the reliability score.
            metric = (stats['reviews'].get('accepted', 0) / stats['terminal_jobs'], stats['completion_rate']) if sufficient else None
        elif priority == 'speed':
            accepted = summarize([t for t in history if t.get('status') == 'succeeded' and t.get('review_status') == 'accepted'])
            sufficient = accepted['execution_seconds']['samples'] >= 5
            metric = accepted['execution_seconds']['median'] if sufficient else None
        else:
            # Across currencies no meaningful ordering exists without a chosen FX policy.
            usd = stats['reported_costs'].get('USD', {})
            accepted_count = stats['reviews'].get('accepted', 0)
            sufficient = (accepted_count >= 5 and stats['cost_samples'] == stats['terminal_jobs']
                          and set(stats['reported_costs']) == {'USD'})
            metric = usd['total'] / accepted_count if sufficient else None
        reasons = ['Meets declared capabilities and privacy policy.',
                   'Uses same-model, same-profile work from the last 30 days under matching provider settings.']
        if sufficient:
            reasons.append('Ranked by observed ' + priority + '; task difficulty and sample bias still matter.')
        else:
            reasons.append('Insufficient comparable evidence; stable name order is not a quality ranking.')
        flags = []
        if model.get('status') == 'unverified':
            flags.append('Model listed; inference access unverified')
        if not sufficient:
            flags.append('At least five comparable samples required; unknown is not zero')
        if not local:
            flags.append('Execution still requires task-specific cloud authorization')
        if model.get('compatibility_warning'):
            flags.append(model['compatibility_warning'])
        candidates.append({'provider': provider, 'model': mid, 'local': local,
                           'capabilities': sorted(capabilities), 'history': stats,
                           'last_work_at': max((t['created_at'] for t in history), default=None),
                           'sufficient_evidence': sufficient, 'ranking_metric': metric,
                           'reasons': reasons, 'uncertainties': flags})
    def order(item):
        metric = item['ranking_metric']
        if priority == 'reliability':
            key = tuple(-v for v in metric) if metric is not None else (0, 0)
        else:
            key = (metric if metric is not None else 0,)
        return (not item['sufficient_evidence'], *key, item['provider'], item['model'])
    candidates.sort(key=order)
    return {'advisory_only': True, 'priority': priority, 'task_profile': task_profile, 'window_days': 30,
            'candidates': candidates[:limit], 'eligible_count': len(candidates), 'excluded': excluded,
            'notice': 'No task was submitted. Recommendations do not grant permission or authorize spending.'}
