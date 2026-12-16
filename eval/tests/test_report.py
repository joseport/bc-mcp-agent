import unittest

from harness.report import render, scrub


def record(**changes):
    base = {"case_id": "EV-01", "category": "normal", "variant": "a", "warmup": False,
            "correct": True, "total_s": 2.0, "tool_calls": [{"name": "List_x", "seconds": 0.5}],
            "tool_call_count": 1, "input_tokens": 100, "output_tokens": 10}
    base.update(changes)
    return base


def batch(*records, **meta):
    base = {"server": "bc", "date": "2026-12-20", "bc_version": "29.2",
            "model": "m1", "tenant_type": "trial sandbox"}
    base.update(meta)
    return {"meta": base, "runs": list(records)}


class RenderTests(unittest.TestCase):
    def test_warmup_runs_are_left_out(self):
        text = render([batch(record(warmup=True, correct=False, total_s=99.0), record())])
        self.assertIn("| normal | 1/1 (100%) | - |", text)
        self.assertNotIn("99", text)

    def test_reports_median_and_range(self):
        text = render([batch(record(total_s=1.0), record(total_s=2.0), record(total_s=9.0))])
        self.assertIn("| Total time (s) | 2.00 (1.00 to 9.00) | - |", text)

    def test_states_run_facts(self):
        text = render([batch(record())])
        for fact in ("2026-12-20", "29.2", "m1", "trial sandbox"):
            self.assertIn(fact, text)

    def test_models_are_reported_separately(self):
        text = render([batch(record()), batch(record(), model="m2")])
        self.assertEqual(text.count("## Model "), 2)

    def test_claude_code_versions_are_reported_separately(self):
        text = render([batch(record(), claude_code_version="2.1.0"),
                       batch(record(), claude_code_version="2.2.0")])
        self.assertEqual(text.count("## Model "), 2)
        self.assertIn("- Agent: Claude Code 2.1.0", text)

    def test_data_from_the_fake_server_is_rejected(self):
        with self.assertRaises(ValueError):
            render([batch(record(), server="fake")])

    def test_no_data_says_so_and_keeps_the_empty_table(self):
        text = render([])
        self.assertIn("No runs yet", text)
        self.assertIn("| normal | - | - |", text)
        self.assertIn("| Total time (s) | - | - |", text)


class ScrubTests(unittest.TestCase):
    def test_removes_private_values_at_any_depth(self):
        data = {"error": "tenant abc-123 failed", "calls": [{"arguments": {"env": "MySandbox"}}]}
        self.assertEqual(
            scrub(data, {"abc-123": "<tenant>", "MySandbox": "<environment>"}),
            {"error": "tenant <tenant> failed", "calls": [{"arguments": {"env": "<environment>"}}]})
