import unittest

from harness.runner import BatchAbort, run_batch

ANSWER = ('{"action": "answered", "invoices": [{"vendor_number": "BCMA-V01", '
          '"vendor_invoice_number": "DEMO-INV-001", "status": "FullMatch", "invoice_amount": 1200}]}')
CASE = {"id": "EV-01", "category": "normal", "prompt": "Review DEMO-INV-001",
        "expected": {"action": "answered", "invoices": [{
            "vendor_number": "BCMA-V01", "vendor_invoice_number": "DEMO-INV-001",
            "status": "FullMatch", "invoice_amount": 1200}]}}


def agent(failure=None):
    async def ask(prompt):
        if failure:
            raise failure
        return {"answer": ANSWER, "tool_calls": [], "tool_call_count": 0}
    return ask


class RunBatchTests(unittest.IsolatedAsyncioTestCase):
    async def batch(self, ask, runs=2):
        saved = []
        await run_batch([CASE], "b", runs, ask, saved.append)
        return saved

    async def test_runs_each_case_and_scores_it(self):
        records = await self.batch(agent())

        self.assertEqual([r["warmup"] for r in records], [True, False])
        self.assertEqual([r["correct"] for r in records], [True, True])

    async def test_a_failed_run_is_recorded_as_not_correct(self):
        records = await self.batch(agent(ValueError("boom")), runs=1)

        self.assertFalse(records[0]["correct"])
        self.assertEqual(records[0]["error"], "ValueError: boom")

    async def test_quota_errors_stop_the_batch_without_recording_a_run(self):
        with self.assertRaises(BatchAbort):
            await self.batch(agent(BatchAbort("quota")))
