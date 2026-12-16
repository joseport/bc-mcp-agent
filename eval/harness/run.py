"""Command line entry point. Run from eval/: python -m harness.run --variant b"""
import argparse
import asyncio
import datetime
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

from .claude_code import ask, clean_env, command, mcp_config
from .report import scrub
from .runner import BatchAbort, run_batch

BC_SETTINGS = ["BC_TENANT_ID", "BC_ENVIRONMENT", "BC_COMPANY", "BC_CLIENT_ID",
               "BC_VERSION", "TENANT_TYPE"]
DEFAULT_MODEL = "claude-sonnet-5-5"
EVAL_DIR = Path(__file__).resolve().parents[1]


def read_env_file(path):
    if not path.exists():
        return {}
    pairs = {}
    for line in path.read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            pairs[key.strip()] = value.strip().strip('"')
    return pairs


def check_settings(server, variant, runs, env):
    needed = BC_SETTINGS + [f"BC_CONFIG_{variant.upper()}"] if server == "bc" else []
    missing = [name for name in needed if not env.get(name)]
    if missing:
        sys.exit(f"Set these as environment variables or in eval/.env: {', '.join(missing)}")
    if server == "bc" and runs < 6:
        sys.exit("Use at least 6 runs: 1 warm-up and 5 scored.")


class ResultFile:
    """One raw file per batch, rewritten after every run so nothing is lost."""

    def __init__(self, path, meta, replacements):
        self.path, self.meta, self.replacements, self.runs = path, meta, replacements, []

    def save(self, record):
        self.runs.append(scrub(record, self.replacements))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"meta": self.meta, "runs": self.runs}, indent=2) + "\n")
        state = "warm-up" if record.get("warmup") else "correct" if record.get("correct") else "wrong"
        print(f"{record.get('case_id')} run {record.get('run')}: {state}", file=sys.stderr)


def parse_arguments():
    parser = argparse.ArgumentParser(description="Run the evaluation cases.")
    parser.add_argument("--variant", choices=["a", "b"], required=True)
    parser.add_argument("--server", choices=["bc", "fake"], default="bc")
    parser.add_argument("--runs", type=int, default=6)
    parser.add_argument("--cases", nargs="*", help="case IDs; default: all")
    return parser.parse_args()


def fake_config(variant):
    """A local stand-in with made-up tool names. It tests the harness, not Business Central."""
    name = f"bc-{variant}"
    return name, {"type": "stdio", "command": sys.executable,
                  "args": ["-B", "-m", "harness.fake_server", variant],
                  "env": {"PYTHONPATH": str(EVAL_DIR)}, "alwaysLoad": True}


async def run(args, env):
    cases = yaml.safe_load((EVAL_DIR / "cases.yaml").read_text())["cases"]
    if args.cases:
        cases = [c for c in cases if c["id"] in args.cases]
        if len(cases) != len(set(args.cases)):
            sys.exit("Unknown case ID")
    system = (EVAL_DIR / "system-prompt.md").read_text()
    model = env.get("CLAUDE_MODEL") or DEFAULT_MODEL
    binary = env.get("CLAUDE_BIN") or shutil.which("claude")
    if not binary:
        sys.exit("Claude Code not found. Install it or set CLAUDE_BIN.")

    now = datetime.datetime.now(datetime.timezone.utc)
    fake = args.server == "fake"
    meta = {"server": args.server, "variant": args.variant, "date": now.date().isoformat(),
            "agent": "Claude Code", "model": model,
            "bc_version": "none" if fake else env["BC_VERSION"],
            "tenant_type": "none (fake server)" if fake else env["TENANT_TYPE"]}
    replacements = {env.get(name): f"<{name}>" for name in
                    ("BC_TENANT_ID", "BC_ENVIRONMENT", "BC_CLIENT_ID") if env.get(name)}
    folder = "results-fake" if fake else "results"
    results = ResultFile(EVAL_DIR / folder / f"{now:%Y%m%dT%H%M%SZ}-{args.variant}.json",
                         meta, replacements)

    server, entry = fake_config(args.variant) if fake else mcp_config(args.server, args.variant, env)
    # The server file holds the tenant ID: it lives in a private temporary folder. Claude
    # Code runs in an empty folder, so it cannot read the cases or project instructions.
    with tempfile.TemporaryDirectory() as private, tempfile.TemporaryDirectory() as empty:
        config = Path(private, "mcp.json")
        config.write_text(json.dumps({"mcpServers": {server: entry}}))
        line = command(binary, model, system, config, server)
        process_env = clean_env(os.environ)

        async def ask_agent(prompt):
            record = await ask(line, prompt, empty, process_env, server)
            meta["claude_code_version"] = record["claude_code_version"]
            return record

        await run_batch(cases, args.variant, args.runs, ask_agent, results.save)


def main():
    args = parse_arguments()
    env = {**read_env_file(EVAL_DIR / ".env"), **os.environ}
    check_settings(args.server, args.variant, args.runs, env)
    try:
        asyncio.run(run(args, env))
    except BatchAbort as abort:
        sys.exit(f"Stopped: {abort}. Completed runs are saved; continue later with --cases.")


if __name__ == "__main__":
    main()
