"""The evaluated agent: Claude Code in print mode, with the tools of one MCP server.

Claude Code is the MCP client and runs the agent loop. This module starts it isolated
from the user's settings and turns its stream-json events into one raw record.
"""
import asyncio
import json
import time

from .runner import BatchAbort

BC_URL = "https://mcp.businesscentral.dynamics.com"
CALLBACK_PORT = 33418
# Claude Code adds this tool itself when tool search is off. It reads no data.
HELPER_TOOLS = {"WaitForMcpServers"}
# Sign-in, permission, quota and service errors say nothing about the agent.
ENVIRONMENT_ERRORS = {401, 403, 429, 500, 502, 503, 529}
KEPT_VARIABLES = ["HOME", "PATH", "USER", "LOGNAME", "SHELL", "TMPDIR", "LANG", "LC_ALL"]


def clean_env(environ):
    """Keeps no API key and nothing from a parent session: the subscription login is used."""
    env = {name: environ[name] for name in KEPT_VARIABLES if name in environ}
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_TOOL_SEARCH="false",
               MCP_CONNECTION_NONBLOCKING="0", MCP_CONNECT_TIMEOUT_MS="30000")
    return env


def mcp_config(server, variant, env):
    """Returns (server name, server entry). For Business Central the entry must match the
    one added with `claude mcp add`, so that the stored sign-in is found."""
    name = f"bc-{variant}"
    return name, {
        "type": "http",
        "url": BC_URL,
        "headers": {"TenantId": env["BC_TENANT_ID"], "EnvironmentName": env["BC_ENVIRONMENT"],
                    "Company": env["BC_COMPANY"],
                    "ConfigurationName": env[f"BC_CONFIG_{variant.upper()}"]},
        "oauth": {"clientId": env["BC_CLIENT_ID"],
                  "callbackPort": int(env.get("BC_CALLBACK_PORT") or CALLBACK_PORT)},
        "alwaysLoad": True,
    }


def command(binary, model, system, config_path, server):
    return [binary, "-p", "--output-format", "stream-json", "--verbose",
            "--model", model, "--system-prompt", system,
            "--setting-sources", "", "--disable-slash-commands", "--tools", "",
            "--strict-mcp-config", "--mcp-config", str(config_path),
            # The whole server is allowed: the start check below rejects anything but reads.
            "--permission-mode", "dontAsk", "--allowedTools", f"mcp__{server}",
            "--no-session-persistence"]


def _blocks(event):
    content = event.get("message", {}).get("content")
    return content if isinstance(content, list) else []


def _check_start(event, server):
    prefix = f"mcp__{server}__"
    others = [t for t in event["tools"] if not t.startswith(prefix) and t not in HELPER_TOOLS]
    if others:
        raise BatchAbort(f"Claude Code is not isolated, it also has: {', '.join(others)}")
    writes = [t for t in event["tools"]
              if t.startswith(prefix) and not t.startswith(f"{prefix}List_")]
    if writes:
        raise BatchAbort(f"{server} offers more than reads: {', '.join(writes)}")
    if not any(t.startswith(prefix) for t in event["tools"]):
        states = [f"{s['name']} is {s['status']}" for s in event.get("mcp_servers", [])]
        raise BatchAbort(f"No tools from {server}: {', '.join(states)}. "
                         "Sign in with `claude`, then /mcp.")


def read_run(events, server):
    """Turns [(seconds when the line arrived, event)] into the record of one run."""
    calls, open_calls = [], {}
    start_event = final = None
    waited = 0.0
    for at, event in events:
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "system" and subtype == "init":
            start_event = event
        elif kind == "system" and subtype == "api_retry":
            waited += event.get("retry_delay_ms", 0) / 1000
        elif kind == "result":
            final = event
        elif kind == "assistant":
            for block in _blocks(event):
                if block.get("type") == "tool_use" and block["name"] not in HELPER_TOOLS:
                    record = {"name": block["name"].removeprefix(f"mcp__{server}__"),
                              "arguments": block.get("input", {}), "seconds": 0.0,
                              "write": not block["name"].startswith(f"mcp__{server}__List_")}
                    calls.append(record)
                    open_calls[block["id"]] = (record, at)
        elif kind == "user":
            for block in _blocks(event):
                if block.get("type") == "tool_result" and block.get("tool_use_id") in open_calls:
                    record, asked = open_calls.pop(block["tool_use_id"])
                    record["seconds"] = at - asked

    if final is None:
        raise RuntimeError("Claude Code printed no result")
    if final.get("is_error") and final.get("api_error_status") in ENVIRONMENT_ERRORS:
        raise BatchAbort(f"Claude API error {final['api_error_status']}: {final.get('result')}")
    if start_event is None:
        raise RuntimeError("Claude Code printed no start event")
    _check_start(start_event, server)
    denied = [d["tool_name"] for d in final.get("permission_denials", [])
              if d["tool_name"].startswith(f"mcp__{server}__List_")]
    if denied:
        raise BatchAbort(f"Claude Code denied a read, check the permissions: {', '.join(denied)}")
    if final.get("is_error"):
        raise RuntimeError(f"{final.get('subtype')}: {final.get('result')}")

    usage = final["usage"]
    cached = usage.get("cache_read_input_tokens", 0)
    return {"answer": final.get("result", ""), "tool_calls": calls, "tool_call_count": len(calls),
            "input_tokens": (usage.get("input_tokens", 0)
                             + usage.get("cache_creation_input_tokens", 0) + cached),
            "cached_input_tokens": cached, "output_tokens": usage.get("output_tokens", 0),
            "total_s": final["duration_ms"] / 1000 - waited, "waited_s": waited,
            "model": start_event.get("model"),
            "claude_code_version": start_event.get("claude_code_version")}


async def ask(line, prompt, cwd, env, server, timeout_s=300):
    """Runs one prompt in a new Claude Code process and returns its record."""
    process = await asyncio.create_subprocess_exec(
        *line, cwd=cwd, env=env, limit=2**26, stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    events, errors = [], []

    async def read_events():
        async for raw in process.stdout:
            text = raw.decode(errors="replace").strip()
            if text.startswith("{"):
                event = json.loads(text)
                events.append((time.perf_counter(), event))
                # Checked on arrival, so a wrong setup is stopped before any tool runs.
                if event.get("type") == "system" and event.get("subtype") == "init":
                    _check_start(event, server)

    async def read_errors():
        errors.append((await process.stderr.read()).decode(errors="replace"))

    async def talk():
        process.stdin.write(prompt.encode())
        process.stdin.close()
        await asyncio.gather(read_events(), read_errors())
        await process.wait()

    try:
        await asyncio.wait_for(talk(), timeout_s)
    except TimeoutError:
        raise TimeoutError(f"Claude Code did not finish in {timeout_s} seconds") from None
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if not any(event.get("type") == "result" for _, event in events):
        raise RuntimeError(f"Claude Code printed no result (exit {process.returncode}): "
                           f"{''.join(errors).strip()[-500:]}")
    return read_run(events, server)
