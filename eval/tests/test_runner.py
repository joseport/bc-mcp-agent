import unittest

from harness.agent import Turn
from harness.mcp_tools import fake_server
from harness.runner import BatchAbort, run_batch

ANSWER = ('{"action": "answered", "invoices": [{"vendor_number": "BCMA-V01", '
          '"vendor_invoice_number": "DEMO-INV-001", "status": "FullMatch", "invoice_amount": 1200}]}')
CASE = {"id": "EV-01", "category": "normal", "prompt": "Review DEMO-INV-001",
        "expected": {"action": "answered", "invoices": [{
            "vendor_number": "BCMA-V01", "vendor_invoice_number": "DEMO-INV-001",
            "status": "FullMatch", "invoice_amount": 1200}]}}


class CallsFirstToolThenAnswers:
    waited_s = 0.0

    def __init__(self, failure=None):
        self.failure = failure

    async def start(self, system, tools):
        self.first = tools[0]["name"]

    async def send(self, prompt):
        if self.failure:
            raise self.failure
        return Turn("", [{"id": None, "name": self.first, "arguments": {}}], 10, 2)

    async def send_results(self, results):
        self.result = results[0]["result"]
        return Turn(ANSWER, [], 20, 3)


class RunBatchTests(unittest.IsolatedAsyncioTestCase):
    async def batch(self, model_factory, runs=2):
        saved = []
        async with fake_server("b") as tools:
            await run_batch([CASE], "b", runs, model_factory, tools, "system", saved.append)
        return saved

    async def test_runs_each_case_through_mcp_and_scores_it(self):
        model = CallsFirstToolThenAnswers()

        records = await self.batch(lambda: model)

        self.assertIn("DEMO-INV-001", model.result)
        self.assertEqual([r["warmup"] for r in records], [True, False])
        self.assertEqual([r["correct"] for r in records], [True, True])
        self.assertEqual(records[0]["tool_calls"][0]["name"], "List_matchCandidates_PAG50100")

    async def test_a_failed_run_is_recorded_as_not_correct(self):
        records = await self.batch(lambda: CallsFirstToolThenAnswers(ValueError("boom")), runs=1)

        self.assertFalse(records[0]["correct"])
        self.assertEqual(records[0]["error"], "ValueError: boom")

    async def test_quota_errors_stop_the_batch_without_recording_a_run(self):
        with self.assertRaises(BatchAbort):
            await self.batch(lambda: CallsFirstToolThenAnswers(BatchAbort("quota")))
