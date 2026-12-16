import unittest

from google.genai import errors, types

from harness.gemini import GeminiModel
from harness.runner import BatchAbort


def response(*parts):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=100, candidates_token_count=7, thoughts_token_count=3))


def rate_limited():
    return errors.APIError(429, {"error": {"code": 429, "message": "slow down", "status": "X"}})


class FakeChat:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)

    async def send_message(self, message):
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class GeminiModelTests(unittest.IsolatedAsyncioTestCase):
    def model(self, *outcomes):
        model = GeminiModel(client=None, name="m", retry_delay_s=0.01)
        model.chat = FakeChat(*outcomes)
        return model

    async def test_reads_text_and_tokens_including_thinking(self):
        turn = await self.model(response(types.Part(text="done"))).send("hi")

        self.assertEqual((turn.text, turn.calls), ("done", []))
        self.assertEqual((turn.input_tokens, turn.output_tokens), (100, 10))

    async def test_reads_function_calls(self):
        call = types.FunctionCall(id="1", name="List_x", args={"filter": "a"})
        turn = await self.model(response(types.Part(function_call=call))).send("hi")

        self.assertEqual(turn.calls, [{"id": "1", "name": "List_x", "arguments": {"filter": "a"}}])

    async def test_waits_and_retries_when_rate_limited(self):
        model = self.model(rate_limited(), response(types.Part(text="ok")))

        turn = await model.send("hi")

        self.assertEqual(turn.text, "ok")
        self.assertGreater(model.waited_s, 0)

    async def test_stops_the_batch_when_the_limit_does_not_clear(self):
        with self.assertRaises(BatchAbort):
            await self.model(*[rate_limited() for _ in range(5)]).send("hi")

    async def test_retries_a_server_error_instead_of_blaming_the_agent(self):
        failure = errors.APIError(500, {"error": {"code": 500, "message": "oops", "status": "X"}})
        turn = await self.model(failure, response(types.Part(text="ok"))).send("hi")

        self.assertEqual(turn.text, "ok")
