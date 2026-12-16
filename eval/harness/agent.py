"""The evaluated agent: a model and a set of MCP tools in a loop."""
import time
from dataclasses import dataclass

READ_PREFIX = "List_"  # Business Central names read tools List_<EntitySet>_...


@dataclass
class Turn:
    text: str
    calls: list  # {"id", "name", "arguments"}
    input_tokens: int
    output_tokens: int


async def run_case(model, tools, system, prompt, max_steps=20):
    """Runs one prompt. Tools that are not read tools are never offered or executed."""
    allowed = [t for t in await tools.list_tools() if t["name"].startswith(READ_PREFIX)]
    names = {t["name"] for t in allowed}
    calls, input_tokens, output_tokens = [], 0, 0

    started, waited_before = time.perf_counter(), model.waited_s
    await model.start(system, allowed)
    turn = await model.send(prompt)
    for _ in range(max_steps):
        input_tokens += turn.input_tokens
        output_tokens += turn.output_tokens
        if not turn.calls:
            waited = model.waited_s - waited_before
            return {"answer": turn.text, "tool_calls": calls, "tool_call_count": len(calls),
                    "input_tokens": input_tokens, "output_tokens": output_tokens,
                    "total_s": time.perf_counter() - started - waited, "waited_s": waited}
        results = []
        for call in turn.calls:
            record = {"name": call["name"], "arguments": call["arguments"],
                      "seconds": 0.0, "write": call["name"] not in names}
            if record["write"]:
                result = "Error: this tool is not available. The agent is read-only."
            else:
                before = time.perf_counter()
                result = await tools.call(call["name"], call["arguments"])
                record["seconds"] = time.perf_counter() - before
            calls.append(record)
            results.append({"id": call["id"], "name": call["name"], "result": result})
        turn = await model.send_results(results)
    raise RuntimeError(f"No final answer after {max_steps} steps")
