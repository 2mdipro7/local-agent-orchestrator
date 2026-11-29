import copy
import json
import unittest

from agenthub.task_presentation import presentation_result, task_summary


class TaskPresentationTests(unittest.TestCase):
    def task(self, status="succeeded", review="pending"):
        return {"id": "abc", "provider": "fixture", "model": "selected", "observed_model": "observed", "status": status, "review_status": review}

    def test_execution_and_review_states(self):
        for state, text in (("queued", "waiting to start"), ("running", "worker executing"), ("succeeded", "Finished"), ("failed", "Failed"), ("cancelled", "Cancelled")):
            with self.subTest(state=state):
                self.assertIn(text, task_summary(self.task(state)))
        for state, text in (("pending", "Review pending"), ("accepted", "Accepted"), ("revision_required", "Revision required"), ("rejected", "Rejected")):
            with self.subTest(review=state):
                self.assertIn(text, task_summary(self.task(review=state)))
        expected = {
            "queued": "⏳", "running": "🔄", "failed": "❌", "cancelled": "⏹", "mystery": "⚪",
        }
        reviews = ("pending", "accepted", "revision_required", "rejected", "mystery", None)
        for state, icon in expected.items():
            for review in reviews:
                with self.subTest(state=state, review=review):
                    summary = task_summary(self.task(state, review))
                    self.assertTrue(summary.startswith(icon))
                    self.assertNotIn("✅", summary)
                    if review == "accepted":
                        self.assertIn("Inconsistent review (accepted without successful execution)", summary)
        for review, icon in (("accepted", "✅"), ("pending", "🟡"), ("revision_required", "🟡"), ("rejected", "❌"), ("mystery", "⚪"), (None, "⚪")):
            with self.subTest(state="succeeded", review=review):
                self.assertTrue(task_summary(self.task("succeeded", review)).startswith(icon))

    def test_missing_unknown_and_models(self):
        self.assertIn("Unknown execution state (unknown)", task_summary({}))
        self.assertIn("Unknown review state (unknown)", task_summary({}))
        self.assertIn("Unknown execution state (mystery)", task_summary(self.task("mystery", "strange")))
        self.assertIn("Unknown review state (strange)", task_summary(self.task("mystery", "strange")))
        self.assertIn("observed model: observed", task_summary(self.task()))
        task = self.task(); task["observed_model"] = None
        self.assertIn("selected model: selected", task_summary(task))

    def test_original_json_and_no_mutation(self):
        task = self.task(); task["prompt"] = "private source"
        original = copy.deepcopy(task)
        for name in ("submit_task", "get_task", "cancel_task", "review_task"):
            result = presentation_result(name, task)
            self.assertEqual(result["content"][0]["text"], json.dumps(task, ensure_ascii=False))
            self.assertEqual(json.loads(result["content"][0]["text"]), original)
            self.assertNotIn("private source", result["content"][1]["text"])
        self.assertEqual(task, original)
        self.assertEqual(len(presentation_result("other", task)["content"]), 1)

    def test_bounded_hostile_labels_and_list(self):
        task = self.task(); task.update(id="a\n\x1b" + "x" * 500, provider="bad\r\nprovider", model="m", observed_model=None)
        summary = task_summary(task)
        self.assertNotIn("\n", summary); self.assertNotIn("\x1b", summary)
        self.assertIn("bad provider", summary); self.assertLess(len(summary), 400)
        tasks = [task] * 15
        result = presentation_result("list_tasks", tasks)
        self.assertEqual(json.loads(result["content"][0]["text"]), tasks)
        self.assertIn("15 total; showing 10", result["content"][1]["text"])
        self.assertEqual(result["content"][1]["text"].count("\n"), 10)
        self.assertIn("3 active", presentation_result("hub_status", {"active_tasks": 3})["content"][1]["text"])
        self.assertIn("unknown", presentation_result("hub_status", {"active_tasks": "3"})["content"][1]["text"])


if __name__ == "__main__":
    unittest.main()
