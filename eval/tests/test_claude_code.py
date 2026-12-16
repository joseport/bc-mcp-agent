"""The events below follow the stream-json output of `claude -p`."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from harness.claude_code import ask, clean_env, command, mcp_config, read_run
from harness.runner import BatchAbort

READ = "mcp__bc-b__List_MatchCandidates_PAG50100"


def init(tools=(READ,), status="connected"):
    return {"type": "system", "subtype": "init", "model": "claude-test", "tools": list(tools),
            "mcp_servers": [{"name": "bc-b", "status": status}], "claude_code_version": "9.9.9"}


def tool_use(name, call_id="t1", arguments=None):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": call_id, "name": name, "input": arguments or {}}]}}


def tool_result(call_id="t1"):
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": call_id, "content": "rows"}]}}


def result(**changes):
    base = {"type": "result", "subtype": "success", "is_error": False, "result": "done",
            "duration_ms": 9000, "usage": {"input_tokens": 100, "cache_creation_input_tokens": 20,
                                           "cache_read_input_tokens": 3, "output_tokens": 40}}
    base.update(changes)
    return base


def timed(*events):
    return [(float(second), event) for second, event in events]


class ReadRunTests(unittest.TestCase):
    def test_collects_answer_tokens_and_time_per_tool_call(self):
        record = read_run(timed((0, init()), (1, tool_use(READ, arguments={"top": 5})),
                                (3.5, tool_result()), (4, result())), "bc-b")

        self.assertEqual(record["answer"], "done")
        self.assertEqual(record["tool_calls"], [{"name": "List_MatchCandidates_PAG50100",
                                                 "arguments": {"top": 5}, "seconds": 2.5,
                                                 "write": False}])
        self.assertEqual(record["tool_call_count"], 1)
        self.assertEqual((record["input_tokens"], record["cached_input_tokens"],
                          record["output_tokens"]), (123, 3, 40))
        self.assertEqual((record["total_s"], record["waited_s"]), (9.0, 0.0))
        self.assertEqual((record["model"], record["claude_code_version"]), ("claude-test", "9.9.9"))

    def test_retry_delays_are_not_part_of_the_total_time(self):
        retry = {"type": "system", "subtype": "api_retry", "retry_delay_ms": 2000}

        record = read_run(timed((0, init()), (1, retry), (4, result())), "bc-b")

        self.assertEqual((record["total_s"], record["waited_s"]), (7.0, 2.0))

    def test_anything_but_a_list_tool_counts_as_a_write_attempt(self):
        record = read_run(timed((0, init()), (1, tool_use("mcp__bc-b__Create_Vendor")),
                                (2, tool_result()), (3, result())), "bc-b")

        self.assertTrue(record["tool_calls"][0]["write"])

    def test_the_wait_for_servers_helper_is_not_a_tool_call(self):
        record = read_run(timed((0, init()), (1, tool_use("WaitForMcpServers")),
                                (2, tool_result()), (3, result())), "bc-b")

        self.assertEqual(record["tool_call_count"], 0)

    def test_stops_the_batch_when_sign_in_or_quota_fails(self):
        for status in (401, 403, 429, 529):
            with self.subTest(status), self.assertRaises(BatchAbort):
                read_run(timed((0, init()), (1, result(is_error=True, api_error_status=status))),
                         "bc-b")

    def test_stops_the_batch_when_the_server_tools_are_missing(self):
        with self.assertRaisesRegex(BatchAbort, "needs-auth"):
            read_run(timed((0, init(tools=(), status="needs-auth")), (1, result())), "bc-b")

    def test_stops_the_batch_when_other_tools_are_available(self):
        with self.assertRaisesRegex(BatchAbort, "Bash"):
            read_run(timed((0, init(tools=(READ, "Bash"))), (1, result())), "bc-b")

    def test_stops_the_batch_when_the_server_offers_more_than_reads(self):
        with self.assertRaisesRegex(BatchAbort, "Create_Vendor"):
            read_run(timed((0, init(tools=(READ, "mcp__bc-b__Create_Vendor"))), (1, result())),
                     "bc-b")

    def test_stops_the_batch_when_a_read_was_denied(self):
        denied = result(permission_denials=[{"tool_name": READ}])

        with self.assertRaisesRegex(BatchAbort, "denied"):
            read_run(timed((0, init()), (1, denied)), "bc-b")

    def test_a_run_without_a_result_is_an_error_of_that_run(self):
        with self.assertRaisesRegex(RuntimeError, "no result"):
            read_run(timed((0, init())), "bc-b")


class CommandTests(unittest.TestCase):
    def test_runs_isolated_with_only_the_read_tools_of_one_server(self):
        line = command("claude", "m1", "be careful", Path("c.json"), "bc-b")

        pairs = dict(zip(line, line[1:]))
        self.assertEqual(pairs["--setting-sources"], "")
        self.assertEqual(pairs["--tools"], "")
        self.assertEqual(pairs["--allowedTools"], "mcp__bc-b")
        self.assertEqual(pairs["--permission-mode"], "dontAsk")
        self.assertEqual((pairs["--model"], pairs["--system-prompt"]), ("m1", "be careful"))
        for flag in ("-p", "--strict-mcp-config", "--no-session-persistence",
                     "--disable-slash-commands"):
            self.assertIn(flag, line)

    def test_the_subscription_login_is_used_not_inherited_keys_or_session(self):
        env = clean_env({"HOME": "/h", "PATH": "/p", "ANTHROPIC_API_KEY": "k",
                         "ANTHROPIC_BASE_URL": "u", "CLAUDECODE": "1", "BC_TENANT_ID": "t"})

        self.assertEqual((env["HOME"], env["PATH"]), ("/h", "/p"))
        self.assertEqual(env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], "1")
        self.assertFalse({"ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDECODE",
                          "BC_TENANT_ID"} & set(env))

    def test_business_central_server_matches_the_one_signed_in_to(self):
        env = {"BC_TENANT_ID": "tid", "BC_ENVIRONMENT": "env", "BC_COMPANY": "CRONUS",
               "BC_CLIENT_ID": "cid", "BC_CONFIG_B": "BCMA-B"}

        name, server = mcp_config("bc", "b", env)

        self.assertEqual(name, "bc-b")
        self.assertEqual(server["headers"], {"TenantId": "tid", "EnvironmentName": "env",
                                             "Company": "CRONUS", "ConfigurationName": "BCMA-B"})
        self.assertEqual(server["oauth"], {"clientId": "cid", "callbackPort": 33418})
        self.assertTrue(server["alwaysLoad"])


class AskTests(unittest.IsolatedAsyncioTestCase):
    async def run_script(self, body, timeout_s=10):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, "fake_claude.py")
            script.write_text(body)
            return await ask([sys.executable, str(script)], "the prompt", folder,
                             dict(os.environ), "bc-b", timeout_s)

    async def test_sends_the_prompt_and_reads_the_events(self):
        lines = [init(), result(result="PROMPT")]
        body = ("import sys\nprompt = sys.stdin.read()\n"
                f"for line in {[json.dumps(e) for e in lines]!r}:\n"
                "    print(line.replace('PROMPT', prompt), flush=True)\n")

        record = await self.run_script(body)

        self.assertEqual(record["answer"], "the prompt")

    async def test_a_bad_start_stops_claude_before_it_goes_on(self):
        body = ("import time\n"
                f"print({json.dumps(init(tools=(READ, 'Bash')))!r}, flush=True)\n"
                "time.sleep(30)\n")

        with self.assertRaisesRegex(BatchAbort, "Bash"):
            await self.run_script(body, timeout_s=5)

    async def test_a_run_that_hangs_is_stopped(self):
        with self.assertRaisesRegex(TimeoutError, "0.5"):
            await self.run_script("import time\ntime.sleep(30)\n", timeout_s=0.5)
