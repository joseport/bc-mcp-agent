"""Runs cases several times and turns each run into one raw record."""
from .agent import run_case
from .scoring import parse_answer, score


class BatchAbort(Exception):
    """The environment failed (quota, sign-in). The run says nothing about the agent."""


async def run_batch(cases, variant, runs, model_factory, tools, system, save):
    """Calls save(record) after every run. The first run of each case is the warm-up."""
    for case in cases:
        for number in range(1, runs + 1):
            record = {"case_id": case["id"], "category": case["category"], "variant": variant,
                      "run": number, "warmup": number == 1}
            try:
                record.update(await run_case(model_factory(), tools, system, case["prompt"]))
                record["reasons"] = score(case["expected"], parse_answer(record["answer"]),
                                          record["tool_calls"])
            except BatchAbort:
                raise
            except Exception as error:
                record.update(error=f"{type(error).__name__}: {error}", reasons=["run failed"],
                              tool_calls=[], tool_call_count=0)
            record["correct"] = not record["reasons"]
            save(record)
