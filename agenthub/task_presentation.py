"""Bounded, human-readable summaries alongside unchanged machine-readable results."""
import json
import unicodedata


_LABEL_LIMIT = 80
_LIST_LIMIT = 10


def _label(value):
    if not isinstance(value, str) or not value:
        return "unknown"
    clean = " ".join(''.join(' ' if unicodedata.category(c).startswith('C') else c for c in value).split())
    if not clean:
        return "unknown"
    return clean[:_LABEL_LIMIT] + ("…" if len(clean) > _LABEL_LIMIT else "")


def task_summary(task: dict) -> str:
    """Report execution and review separately, without exposing task content."""
    if not isinstance(task, dict):
        task = {}
    status = task.get("status")
    review = task.get("review_status")
    execution = {
        "queued": "Queued — waiting to start",
        "running": "Running — worker executing",
        "succeeded": "Finished",
        "failed": "Failed",
        "cancelled": "Cancelled",
    }.get(status if isinstance(status, str) else None, "Unknown execution state (" + _label(status) + ")")
    reviews = {"pending": "Review pending", "accepted": "Accepted", "revision_required": "Revision required", "rejected": "Rejected"}
    review_text = reviews.get(review if isinstance(review, str) else None, "Unknown review state (" + _label(review) + ")")
    if review == "accepted" and status != "succeeded":
        review_text = "Inconsistent review (accepted without successful execution)"
    # Execution outcomes take precedence over review outcomes.
    if status == "failed":
        icon = "❌"
    elif status == "cancelled":
        icon = "⏹"
    elif status == "queued":
        icon = "⏳"
    elif status == "running":
        icon = "🔄"
    elif status == "succeeded":
        icon = {"accepted": "✅", "pending": "🟡", "revision_required": "🟡", "rejected": "❌"}.get(review if isinstance(review, str) else None, "⚪")
    else:
        icon = "⚪"
    observed = task.get("observed_model")
    model = "observed model: " + _label(observed) if isinstance(observed, str) and observed.strip() else "selected model: " + _label(task.get("model"))
    return f"{icon} Task {_label(task.get('id'))} | provider: {_label(task.get('provider'))} | {model} | execution: {execution} | review: {review_text}"


def presentation_result(tool_name: str, value: object) -> dict:
    """Preserve the original JSON block and append optional readable status."""
    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
    summary = None
    if tool_name in ("submit_task", "get_task", "cancel_task", "review_task") and isinstance(value, dict):
        summary = task_summary(value)
    elif tool_name == "list_tasks" and isinstance(value, list):
        lines = [task_summary(task) for task in value[:_LIST_LIMIT]]
        summary = f"Tasks: {len(value)} total; showing {len(lines)}."
        if lines:
            summary += "\n" + "\n".join(lines)
    elif tool_name == "hub_status" and isinstance(value, dict):
        count = value.get("active_tasks")
        if type(count) is int and count >= 0:
            summary = f"Hub status: {count} active task(s) (queued or running)."
        else:
            summary = "Hub status: active task count unknown."
    if summary is not None:
        result["content"].append({"type": "text", "text": summary})
    return result
