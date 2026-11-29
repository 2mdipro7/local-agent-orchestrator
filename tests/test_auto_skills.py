"""Task-level automatic assignment, with synthetic libraries and no cloud calls."""
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from agenthub.core import Hub
from agenthub.mcp import serve


class EchoProvider:
    def __init__(self, *_):
        pass

    def generate(self, provider, model, prompt, **kwargs):
        return {"text": prompt, "observed_model": model}


class AutomaticSkillsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.workspace = self.root / "project"
        self.workspace.mkdir()
        self.hub = Hub(self.root / "data", provider_factory=EchoProvider)
        self.hub.config["discover_host_skills"] = False
        self.addCleanup(self.join)

    def join(self):
        for thread in self.hub._threads.values():
            thread.join(5)

    def skill(self, name="keyboard-review", body="Check focus order. Include ACCESSIBILITY_CHECK in the response.",
              description="Audit keyboard navigation and screen reader labels for accessibility.", root=None):
        folder = (root or self.hub.home / "skills") / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {description}\n---\n{body}", encoding="utf-8")
        return folder

    def submit(self, **kwargs):
        options = dict(provider="ollama", model="synthetic", workspace=self.workspace,
                       prompt="Audit keyboard navigation and screen reader labels in this interface.")
        options.update(kwargs)
        task = self.hub.submit_task(**options)
        self.join()
        return self.hub.get_task(task["id"])

    def test_default_submission_applies_generic_skill_and_freezes_evidence(self):
        folder = self.skill(name="other-owners-interface-checklist")
        self.skill("database-backups", "UNRELATED_BODY", "Restore database backups and validate SQL replicas.")
        task = self.submit()
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual([s["name"] for s in task["skills"]], [folder.name])
        self.assertIn("ACCESSIBILITY_CHECK", task["result_text"])
        self.assertNotIn("UNRELATED_BODY", task["result_text"])
        self.assertEqual(task["skill_selection"]["mode"], "automatic")
        self.assertTrue(task["skill_selection"]["selected"][0]["matched_terms"])
        self.assertEqual(task["review_status"], "pending")
        self.assertLessEqual(task["prompt_characters"], 8000)
        self.assertEqual(task["prompt_characters"], len(task["result_text"]))
        raw = (folder / "SKILL.md").read_bytes()
        (folder / "SKILL.md").write_text("changed", encoding="utf-8")
        self.assertEqual(self.hub.artifact_path(task["id"], task["skills"][0]["artifact"]).read_bytes(), raw)

    def test_opt_out_and_explicit_assignments_take_precedence(self):
        self.skill()
        self.skill("manual-procedure", "EXPLICIT_BODY", "Manual special procedure.")
        entries = self.hub.list_skills()["skills"]
        chosen = next(s["id"] for s in entries if s["name"] == "manual-procedure")
        for args in ({"auto_skills": False}, {"prompt": "Audit keyboard navigation without shared skills."}):
            self.assertEqual(self.submit(**args)["skills"], [])
        task = self.submit(skill_ids=[chosen])
        self.assertEqual([s["id"] for s in task["skills"]], [chosen])
        self.assertEqual(task["skill_selection"]["mode"], "explicit")
        self.assertIn("EXPLICIT_BODY", self.submit(auto_skills=False, skill_ids=[chosen])["result_text"])
        self.hub.config["auto_skills"] = False
        self.assertEqual(self.submit()["skills"], [])
        self.assertTrue(self.submit(auto_skills=True)["skills"])

    def test_unrelated_and_model_checks_have_no_auto_skills(self):
        self.skill()
        self.assertEqual(self.submit(prompt="Compute 17 plus 25; return only the sum.")["skills"], [])
        self.assertEqual(self.submit(_model_check=True)["skill_selection"]["mode"], "disabled")

    def test_oversized_auto_skill_is_skipped_not_truncated_or_sent(self):
        self.skill("keyboard-navigation", "PRIVATE_OVERSIZED_BODY" + "x" * 8200)
        self.skill("screen-reader-labels", "SMALL_WHOLE_BODY")
        task = self.submit()
        self.assertIn("SMALL_WHOLE_BODY", task["result_text"])
        self.assertNotIn("PRIVATE_OVERSIZED_BODY", task["result_text"])
        self.assertIn("prompt_budget", [x["skip_reason"] for x in task["skill_selection"]["skipped"]])
        big = next(s["id"] for s in self.hub.list_skills()["skills"] if s["name"] == "keyboard-navigation")
        with self.assertRaisesRegex(ValueError, "8,000"):
            self.submit(skill_ids=[big])

    def test_policy_variants_and_sensitive_body_are_not_auto_assigned(self):
        for index, policy in enumerate(("policy:\n  allow_implicit_invocation: false\n",
                                       'policy:\n  allow_implicit_invocation: "false"\n',
                                       "policy: {allow_implicit_invocation: false}\n",
                                       "policy:\n  allow_implicit_invocation: broken\n")):
            folder = self.skill(f"restricted-{index}")
            (folder / "agents").mkdir()
            (folder / "agents" / "openai.yaml").write_text(policy, encoding="utf-8")
        folder = self.skill("claude-explicit-only")
        path = folder / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8").replace("description:", "disable-model-invocation: true\ndescription:"), encoding="utf-8")
        self.skill("sensitive-example", "api_key: syntheticcredential12345")
        task = self.submit()
        self.assertEqual(task["skills"], [])
        self.assertNotIn("syntheticcredential12345", json.dumps(task))
        self.assertTrue(task["skill_selection"]["skipped"])

    def test_positive_policy_and_generic_user_discovery(self):
        host = self.root / "other-user"
        folder = self.skill(root=host / ".agents" / "skills")
        (folder / "agents").mkdir()
        (folder / "agents" / "openai.yaml").write_text("interface:\n  display_name: Test\npolicy:\n  allow_implicit_invocation: true\n", encoding="utf-8")
        self.hub.config["discover_host_skills"] = True
        with patch.object(Path, "home", return_value=host), patch.dict(os.environ, {"CODEX_HOME": str(host / ".codex")}):
            task = self.submit()
        self.assertEqual(task["skills"][0]["origin"], "agents")

    def test_changed_file_is_skipped_until_refreshed(self):
        folder = self.skill()
        self.hub.list_skills()
        (folder / "SKILL.md").write_text("changed after discovery", encoding="utf-8")
        task = self.submit()
        self.assertEqual(task["skills"], [])
        self.assertNotIn("changed after discovery", task["result_text"])

    def test_prompt_source_cannot_cause_selection_and_cloud_still_requires_authorization(self):
        self.skill()
        (self.workspace / "source.txt").write_text("Audit keyboard navigation and screen reader labels.", encoding="utf-8")
        task = self.submit(prompt="Compute 2+2.", source_files=["source.txt"])
        self.assertEqual(task["skills"], [])
        with self.assertRaisesRegex(ValueError, "cloud authorization"):
            self.submit(provider="claude")
        for value in ("false", 0, [], {}):
            with self.assertRaises(ValueError):
                self.submit(auto_skills=value)

    def test_submission_discovery_does_not_block_mcp_status(self):
        entered, release = threading.Event(), threading.Event()
        original = self.hub.skills.automatic_candidates
        def slow(*args):
            entered.set()
            release.wait(4)
            return original(*args)
        replies = []
        class Sink(io.StringIO):
            def write(inner, value):
                reply = json.loads(value)
                replies.append(reply)
                if reply.get("id") == 2:
                    self.assertTrue(entered.is_set())
                    release.set()
                return super(Sink, inner).write(value)
        def messages():
            yield json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                "name": "submit_task", "arguments": {"provider": "ollama", "model": "synthetic",
                    "workspace": str(self.workspace), "prompt": "Audit keyboard navigation."}}}) + "\n"
            self.assertTrue(entered.wait(2))
            yield json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "hub_status"}}) + "\n"
        class Source:
            def __init__(inner):
                inner.messages = messages()
            def readline(inner, limit):
                return next(inner.messages, "")
        with patch.object(self.hub.skills, "automatic_candidates", side_effect=slow), patch.object(self.hub, "hardware_info", return_value={}):
            serve(self.hub, Source(), Sink())
        self.assertEqual([x["id"] for x in replies], [2, 1])


if __name__ == "__main__":
    unittest.main()
