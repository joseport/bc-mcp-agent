"""Gemini adapter for the agent loop."""
import asyncio

from google.genai import errors, types

from .agent import Turn
from .runner import BatchAbort

ATTEMPTS = 5


class GeminiModel:
    """One instance per run: it holds the conversation and the time spent waiting."""

    def __init__(self, client, name, retry_delay_s=30.0):
        self.client, self.name, self.retry_delay_s = client, name, retry_delay_s
        self.waited_s = 0.0
        self.chat = None

    async def start(self, system, tools):
        declarations = [types.FunctionDeclaration(name=t["name"], description=t["description"],
                                                  parameters_json_schema=t["schema"])
                        for t in tools]
        self.chat = self.client.aio.chats.create(model=self.name, config=types.GenerateContentConfig(
            system_instruction=system, temperature=0,
            tools=[types.Tool(function_declarations=declarations)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)))

    async def send(self, prompt):
        return await self._send(prompt)

    async def send_results(self, results):
        return await self._send([types.Part(function_response=types.FunctionResponse(
            id=r["id"], name=r["name"], response={"result": r["result"]})) for r in results])

    async def _send(self, message):
        for attempt in range(1, ATTEMPTS + 1):
            try:
                response = await self.chat.send_message(message)
                break
            except errors.APIError as error:
                if error.code not in (401, 403, 429, 500, 503):
                    raise
                if error.code in (401, 403) or attempt == ATTEMPTS:
                    raise BatchAbort(f"Gemini API error {error.code}: {error.message}") from error
                delay = self.retry_delay_s * attempt
                await asyncio.sleep(delay)
                self.waited_s += delay
        content = response.candidates[0].content
        parts = (content and content.parts) or []
        usage = response.usage_metadata
        return Turn(
            text="".join(p.text for p in parts if p.text and not p.thought),
            calls=[{"id": p.function_call.id, "name": p.function_call.name,
                    "arguments": dict(p.function_call.args or {})} for p in parts if p.function_call],
            input_tokens=(usage.prompt_token_count or 0) + (usage.tool_use_prompt_token_count or 0),
            output_tokens=(usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0))
