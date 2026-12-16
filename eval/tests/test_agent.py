import unittest

from harness.agent import Turn, run_case


class ScriptedModel:
    def __init__(self, *turns):
        self.turns = list(turns)
        self.results = []
        self.waited_s = 0.0

    async def start(self, system, tools):
        self.tools = [t["name"] for t in tools]

    async def send(self, prompt):
        return self.turns.pop(0)

    async def send_results(self, results):
        self.results += results
        return self.turns.pop(0)


class FakeTools:
    def __init__(self):
        self.called = []

    async def list_tools(self):
        return [{"name": n, "description": "", "schema": {"type": "object"}}
                for n in ("List_matchCandidates_PAG50100", "Delete_purchaseInvoice_PAG1")]

    async def call(self, name, arguments):
        self.called.append(name)
        return "rows"


def turn(text="", calls=(), tokens=(10, 5)):
    return Turn(text, [{"id": None, "name": n, "arguments": {}} for n in calls], *tokens)


class RunCaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_runs_tool_calls_and_adds_up_tokens(self):
        model = ScriptedModel(turn(calls=["List_matchCandidates_PAG50100"]), turn("final"))
        tools = FakeTools()

        result = await run_case(model, tools, "system", "prompt")

        self.assertEqual(result["answer"], "final")
        self.assertEqual(result["tool_call_count"], 1)
        self.assertEqual((result["input_tokens"], result["output_tokens"]), (20, 10))
        self.assertGreaterEqual(result["tool_calls"][0]["seconds"], 0)

    async def test_only_read_tools_are_offered_or_executed(self):
        model = ScriptedModel(turn(calls=["Delete_purchaseInvoice_PAG1"]), turn("final"))
        tools = FakeTools()

        result = await run_case(model, tools, "system", "prompt")

        self.assertEqual(model.tools, ["List_matchCandidates_PAG50100"])
        self.assertEqual(tools.called, [])
        self.assertTrue(result["tool_calls"][0]["write"])

    async def test_stops_after_the_step_limit(self):
        calls = [turn(calls=["List_matchCandidates_PAG50100"]) for _ in range(5)]
        with self.assertRaises(RuntimeError):
            await run_case(ScriptedModel(*calls), FakeTools(), "s", "p", max_steps=3)
