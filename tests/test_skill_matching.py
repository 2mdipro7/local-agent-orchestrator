from copy import deepcopy
import unittest

from agenthub.skill_matching import rank_skills


def skill(skill_id, name, description="", **extra):
    return {"id": skill_id, "name": name, "description": description,
            "sha256": "hash-" + skill_id, **extra}


class SkillMatchingTests(unittest.TestCase):
    def test_description_matches_without_skill_name_or_known_owner(self):
        entries = [
            skill("access", "accessible-interface-review",
                  "Accessibility audits covering keyboard navigation and screen reader labels."),
            skill("sql", "database-check", "SQL query optimization and index planning."),
            skill("law", "legal-contract-review", "Review legal contracts and indemnity clauses."),
        ]
        matches = rank_skills("Audit keyboard navigation and screen reader labels", entries)
        self.assertEqual([entry["id"] for entry in matches], ["access"])
        self.assertIn("keyboard", matches[0]["matched_terms"])
        self.assertGreater(matches[0]["score"], 0)

    def test_unfamiliar_owner_specific_name_uses_description(self):
        entries = [skill("story", "Zéphyr-atelier-47",
                         "Turn customer interview notes into compelling case studies."),
                   skill("other", "Blue-Otter", "Repair bicycle wheels and tire punctures.")]
        self.assertEqual([item["id"] for item in rank_skills(
            "Summarize these customer interview notes into a case study", entries)], ["story"])

    def test_empty_and_unrelated_prompts_return_no_match(self):
        entries = [skill("sql", "sql-query", "Optimize relational database indexes.")]
        for prompt in ("", "please help", "Compute 2+2", "Plan a seaside picnic"):
            with self.subTest(prompt=prompt):
                self.assertEqual(rank_skills(prompt, entries), [])

    def test_scaffolding_does_not_select_generic_engineering_or_writing(self):
        entries = [skill("engineering", "engineering-review", "Engineer correct task results."),
                   skill("writing", "writing", "Write one line with the correct answer.")]
        self.assertEqual(rank_skills(
            "Role: engineer. Task: compute 2+2. Return one line. Acceptance: correct answer.", entries), [])
        self.assertEqual(rank_skills(
            "Role: Engineer\nTask: compute 2+2\nReturn: one line\nAcceptance: correct answer", entries), [])

    def test_hyphens_underscores_plurals_and_name_phrase_bonus(self):
        entries = [skill("description", "unfamiliar-process", "Customer interviews and case studies."),
                   skill("name", "customer_interview", "Customer interviews and case studies.")]
        matches = rank_skills("Analyze customer-interviews for case studies", entries)
        self.assertEqual(matches[0]["id"], "name")
        self.assertEqual(matches[0]["matched_terms"], ["case", "customer", "interview", "study"])
        self.assertIn("name phrase", matches[0]["reason"])

    def test_single_generic_overlap_is_insufficient(self):
        self.assertEqual(rank_skills("Explain customer retention", [
            skill("story", "customer-story", "Narrative customer interview case studies.")]), [])

    def test_specific_single_word_name_can_be_requested(self):
        self.assertEqual([item["id"] for item in rank_skills("Use Kubernetes", [
            skill("k8s", "Kubernetes", "Container orchestration.")])], ["k8s"])

    def test_deterministic_stable_id_tie_break(self):
        entries = [skill("z", "red-report", "Keyboard navigation labels."),
                   skill("a", "blue-report", "Keyboard navigation labels.")]
        forward = rank_skills("Audit keyboard navigation labels", entries)
        self.assertEqual([item["id"] for item in forward], ["a", "z"])
        self.assertEqual(forward, rank_skills("Audit keyboard navigation labels", entries[::-1]))

    def test_duplicate_names_and_hashes_keep_strongest_transitively(self):
        entries = [skill("weak", "story-workflow", "Customer interviews.", sha256="shared"),
                   skill("winner", "STORY-WORKFLOW", "Customer interviews case studies.", sha256="different"),
                   skill("cached", "cached-other", "Customer interviews.", sha256="shared")]
        matches = rank_skills("Customer interviews case studies", entries)
        self.assertEqual([item["id"] for item in matches], ["winner"])

    def test_empty_hashes_do_not_deduplicate_different_names(self):
        entries = [skill("a", "red-report", "Keyboard navigation.", sha256=""),
                   skill("b", "blue-report", "Keyboard navigation.", sha256="")]
        self.assertEqual(len(rank_skills("Audit keyboard navigation", entries)), 2)

    def test_compatibility_normalized_duplicate_names_keep_strongest(self):
        entries = [skill("weak", "ＣＡＳＥ－ＳＴＯＲＹ", "Customer interviews."),
                   skill("strong", "case-story", "Customer interviews case studies.")]
        matches = rank_skills("Customer interviews case studies", entries)
        self.assertEqual([item["id"] for item in matches], ["strong"])

    def test_weak_incidental_language_matches_do_not_append_tools(self):
        entries = [
            skill("prose", "client-prose-polish", "Rewrite client updates in natural language. "
                  "Remove AI wording and preserve supplied facts."),
            skill("scraper", "browser-extraction", "Extract websites using AI and natural language."),
            skill("template", "template-construction", "Update templates using natural language."),
            skill("writer", "document-composition", "Rewrite documents preserving facts."),
        ]
        matches = rank_skills("Rewrite this client update in natural language, remove AI wording "
                              "and preserve the supplied facts.", entries)
        self.assertEqual([item["id"] for item in matches], ["prose"])

    def test_weak_incidental_interface_matches_do_not_append_tools(self):
        entries = [
            skill("access", "accessible-interface-audits", "Accessibility audits covering "
                  "keyboard navigation and screen reader labels."),
            skill("layout", "desktop-layout-design", "Design application layouts with keyboard "
                  "navigation and screen reader helpers."),
            skill("ui", "widget-construction", "Application widgets and screen reader helpers."),
        ]
        matches = rank_skills("Audit keyboard navigation and screen reader labels", entries)
        self.assertEqual([item["id"] for item in matches], ["access"])

    def test_equally_relevant_complementary_skills_both_survive(self):
        entries = [skill("keyboard", "keyboard-navigation", "Audit focus order."),
                   skill("reader", "reader-labels", "Audit spoken names."),
                   skill("incidental", "report-format", "Spoken keyboard language.")]
        matches = rank_skills("Audit keyboard navigation and reader labels", entries)
        self.assertEqual({item["id"] for item in matches}, {"keyboard", "reader"})
        self.assertEqual(matches, rank_skills("Audit keyboard navigation and reader labels", entries[::-1]))

    def test_unicode_letters_marks_casefold_and_compatibility(self):
        entries = [skill("bn", "অরুণ-প্রক্রিয়া", "বাংলা সাক্ষাৎকার বিশ্লেষণ এবং প্রতিবেদন"),
                   skill("fr", "atelier-école", "Analyse des entretiens clients et études.")]
        self.assertEqual([item["id"] for item in rank_skills(
            "বাংলা সাক্ষাৎকার বিশ্লেষণ", entries)], ["bn"])
        self.assertEqual([item["id"] for item in rank_skills(
            "Analyse des ENTRETIENS clients et e\u0301tudes", entries)], ["fr"])
        self.assertEqual([item["id"] for item in rank_skills("Use Ｋｕｂｅｒｎｅｔｅｓ", [
            skill("k8s", "Kubernetes")])], ["k8s"])

    def test_negative_only_mentions_are_not_positive_evidence(self):
        entries = [skill("sql", "sql-query", "SQL queries and database indexes."),
                   skill("access", "keyboard-check", "Keyboard navigation and screen reader labels.")]
        self.assertEqual([item["id"] for item in rank_skills(
            "Audit keyboard navigation and screen reader labels; do not use SQL queries or database indexes.",
            entries)], ["access"])
        self.assertEqual(rank_skills("Do not use sql-query", entries), [])
        self.assertEqual(rank_skills("Avoid SQL queries and database indexes", entries), [])

    def test_explicit_negative_skill_name_overrides_positive_description(self):
        self.assertEqual(rank_skills(
            "Audit keyboard navigation; don't use keyboard-check.",
            [skill("access", "keyboard-check", "Audit keyboard navigation.")]), [])

    def test_not_only_is_not_negative_constraint(self):
        self.assertEqual(len(rank_skills("Not only keyboard navigation but screen reader labels", [
            skill("access", "accessibility-check", "Keyboard navigation and screen reader labels.")])), 1)

    def test_disabled_policy_excludes_entry(self):
        entries = [skill("blocked", "keyboard-navigation", auto_selectable=False),
                   skill("allowed", "navigation-check", "Keyboard navigation.", auto_selectable=True)]
        self.assertEqual([item["id"] for item in rank_skills("Audit keyboard navigation", entries)], ["allowed"])

    def test_synthetic_cross_domain_relevance_dataset(self):
        entries = [
            skill("story", "customer-case-study", "Customer interview notes and case studies."),
            skill("domain", "LedgerPro customer story", "Write LedgerPro customer stories and ERP migration case studies."),
            skill("access", "accessibility-audit", "Audit keyboard navigation and screen reader labels."),
            skill("python", "Python debugging", "Debug Python traceback and exceptions."),
            skill("books", "bookkeeping-reconciliation", "Reconcile invoices and bank transactions."),
            skill("design", "visual-design", "Design typography and color palettes."),
            skill("bn", "বাংলা প্রতিবেদন", "বাংলা সাক্ষাৎকার বিশ্লেষণ এবং প্রতিবেদন"),
            skill("fr", "analyse-entretiens", "Analyse des entretiens clients et études."),
            skill("disabled", "keyboard navigation", "Audit keyboard navigation.", auto_selectable=False),
        ]
        cases = [
            ("Draft a customer case study from supplied notes", {"story"}, {"domain"}),
            ("Draft a LedgerPro customer case study from notes", {"domain"}, set()),
            ("Audit keyboard navigation and screen reader labels", {"access"}, {"disabled", "domain"}),
            ("Debug Python traceback and exceptions", {"python"}, {"books"}),
            ("Reconcile invoices and bank transactions", {"books"}, {"python"}),
            ("Design typography and color palettes", {"design"}, {"access"}),
            ("বাংলা সাক্ষাৎকার বিশ্লেষণ", {"bn"}, {"fr"}),
            ("Analyse des entretiens clients et études", {"fr"}, {"bn"}),
            ("Draft customer case study; do not use LedgerPro", {"story"}, {"domain"}),
            ("Role: Python debugging\nTask: reconcile invoices and bank transactions\nAcceptance: keyboard navigation", {"books"}, {"python", "access"}),
            ("Help with the project", set(), {e["id"] for e in entries}),
            ("Avoid keyboard navigation and screen reader labels", set(), {"access", "disabled"}),
        ]
        for prompt, expected, excluded in cases:
            with self.subTest(prompt=prompt):
                ids = {item["id"] for item in rank_skills(prompt, entries)}
                self.assertTrue(expected <= ids, (expected, ids))
                self.assertFalse(excluded & ids, (excluded, ids))

    def test_domain_anchor_alternatives_and_exclusion(self):
        entries = [skill("domain", "LedgerPro ERP stories",
                         "LedgerPro ERP migration customer case studies.")]
        for prompt in ("LedgerPro customer case studies", "ERP customer case studies"):
            with self.subTest(prompt=prompt):
                self.assertEqual([x["id"] for x in rank_skills(prompt, entries)], ["domain"])
        self.assertEqual(rank_skills("Customer case studies without LedgerPro", entries), [])
        self.assertEqual(rank_skills("LedgerPro customer case studies; avoid ERP", entries), [])

    def test_only_display_metadata_and_no_input_mutation(self):
        entries = [skill("hidden", "unrelated", "Flower arranging.",
                         path="keyboard/navigation", origin="keyboard navigation", body="keyboard navigation"),
                   skill("real", "navigation-check", "Keyboard navigation.", custom={"keep": 1})]
        before = deepcopy(entries)
        matches = rank_skills("Audit keyboard navigation", entries)
        self.assertEqual([item["id"] for item in matches], ["real"])
        self.assertEqual(matches[0]["custom"], {"keep": 1})
        self.assertEqual(entries, before)
        self.assertNotIn("score", entries[1])


if __name__ == "__main__":
    unittest.main()
