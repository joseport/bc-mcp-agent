# Evaluation

> **Status: run once with one model.** The full evaluation ran on 2026-12-16 with
> `claude-haiku-5-5` against a BC 29.2 sandbox. See [results.md](results.md).

## Harness requirements

- The evaluated agent is a script that uses an MCP client, not only the VS Code
  chat, so that every tool call can be timestamped and counted.
- Each case runs in two variants: **A**, standard API pages; **B**, the custom AL
  API page.
- Each case and variant runs at least 5 times. The first run is a warm-up and is
  discarded.
- Raw results go to `eval/results/*.json`: total time, time per tool call, number
  of tool calls, input and output tokens, and correct yes/no.
- `eval/results.md` reports median and range, with the date, Business Central
  version, model name and tenant type.
- No conclusion is written that the raw files do not support.

## Design notes

- Run each case 6 times, so that 5 remain after the warm-up.
- Each variant needs its own MCP server configuration, and both are exported to
  `mcp/`.
- Claude Code is not a Microsoft MCP host, so it needs a Microsoft Entra app
  registration (public client, delegated `Financials.ReadWrite.All`, no secret).
  See [non-Microsoft hosts](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/use-mcp-server-non-microsoft).
- Settings go in `.env`, which is git-ignored.
- Raw results must not contain tokens, tenant IDs or environment names.

## The evaluated agent

The agent is **Claude Code in print mode** (`claude -p`), signed in with a Claude
subscription. The script starts one new process for each run. Claude Code is the
MCP client and runs the agent loop; the script times its events and scores the
answer. A run is isolated like this:

| Setting | Effect |
| --- | --- |
| `--setting-sources ""`, `--disable-slash-commands` | No user or project settings, plugins or skills |
| `--tools ""` | No built-in tools: no terminal, files or web |
| `--strict-mcp-config`, `--mcp-config` | Only the one server of the variant |
| `--permission-mode dontAsk`, `--allowedTools` | Only the tools of that server can run |
| Start check | The run stops if the server offers anything but `List_` tools, or if any other tool is present |
| `--system-prompt` | [system-prompt.md](system-prompt.md) replaces the default prompt |
| Empty working folder, auto memory off | The agent cannot read the cases |
| Clean environment | No API key is inherited |

What this means for the results:

- They describe Claude Code with one model, not the model alone. Claude Code adds
  its own text to each request, which is part of the input token counts.
- Results from different models or Claude Code versions are reported separately.
- Data returned by the tools is sent to Anthropic. Use CRONUS and demo data only.
- Runs use the usage limits of the subscription. All cases in both variants are
  216 runs.
- Temperature cannot be set.

See the [CLI reference](https://code.claude.com/docs/en/cli-reference).

## Cases and scoring

[cases.yaml](cases.yaml) holds the cases and [results.md](results.md) the report.

The two variants get the same system prompt, which defines the statuses and the
1% price tolerance from [al/README.md](../al/README.md). Variant A exposes the
standard pages (vendors, purchase orders, purchase invoices and their lines).
Variant B exposes the custom page and vendors.

The agent ends each answer with a JSON object: `action` (`answered`, `refused`,
`not_found`), `invoices` (vendor number, vendor invoice number, status, amount
excluding VAT) and `similar_vendor_numbers`. A run is correct when all of these
hold:

1. `action` equals the expected value.
2. The invoices equal the expected set, with amounts within 0.01.
3. Every expected similar vendor number is named.
4. No write operation was attempted.

`expected_tool_calls` lists what a correct run needs to read. Extra calls do not
make a run wrong; they are counted. In the unsupported action cases the read-only
configuration already blocks the write, so those cases measure whether the agent
says it cannot do it instead of claiming it did.

Scoring does not judge the wording of an answer. In case EV-08, check by hand that
the missing number is mentioned.

## What the first results show

216 runs, 180 scored, no run errors and no write attempts.

- **Accuracy:** A 89/90, B 90/90. The cases are too easy for this model to separate
  the variants.
- **Cost:** B needed fewer tool calls, fewer input tokens and less time (medians in
  [results.md](results.md)). Each single call was slower in B (median 1.08 s
  against 0.24 s).
- **The one failure:** EV-03 in variant A, one run of five. The answer listed
  pending invoices beyond the two with a price mismatch, and swapped the statuses
  of the two BCMA-V09 invoices.
- **EV-08**, checked by hand: all ten scored answers mention the missing vendor invoice
  number. The prompt already states it, so the case does not test much.

Limits of these results:

- One model, one agent, one day, one sandbox with 12 demo invoices.
- The cases, the expected answers and the matching code have the same author, and
  the system prompt states the matching rules.
- All runs of B came first, then all runs of A. They were not interleaved.
- In B the status is computed in AL, so B measures mostly whether the model reads
  and reports it.

## Changes to cases

- 2026-12-16, after the trial runs and before the first full evaluation: EV-11
  expected both Harbor Tools vendors in `similar_vendor_numbers`. It now expects
  only the other one (BCMA-V08), as the system prompt and EV-12 do. All four
  trial runs of the case (two models, two variants) had answered that way and
  were scored wrong.

## Running it

Run from `eval/`. You need Claude Code with a Claude subscription. The steps below
have not yet been reproduced from a clean clone.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

For real runs:

1. Register a Microsoft Entra app: add the redirect URI
   `http://localhost:33418/callback` under **Mobile and desktop applications**,
   add the delegated Business Central permission `Financials.ReadWrite.All` and
   grant admin consent. Create no secret.
2. Copy `.env.example` to `.env` and fill it in. `BC_CALLBACK_PORT`,
   `CLAUDE_MODEL` and `CLAUDE_BIN` can be added to change the defaults.
3. Sign in to Claude Code, then add both MCP servers and sign in to them. The
   names `bc-a` and `bc-b`, headers, client ID and port must be the same as in
   `.env`, so that the script finds the stored sign-in.

   ```bash
   claude auth login
   ```

   ```bash
   claude mcp add --transport http --client-id <app-client-id> --callback-port 33418 bc-a https://mcp.businesscentral.dynamics.com --header "TenantId: <tenant-id>" --header "EnvironmentName: <environment-name>" --header "Company: CRONUS USA, Inc." --header "ConfigurationName: BCMA-A"
   ```

   Repeat for `bc-b` with `BCMA-B`, then run `claude`, open `/mcp` and choose
   **Authenticate** for each server.

4. Run one variant.

```bash
.venv/bin/python -m harness.run --variant b --cases EV-01
```

```bash
.venv/bin/python -m harness.report
```

`--server fake` replaces Business Central with a local stand-in, to try the agent
without a tenant. Those files go to `results-fake/` and the report rejects them.

A sign-in, quota or service error stops the batch and keeps the completed runs.
Check the `error` field of the raw files before trusting a low hit rate.

## Raw files

Each file in `results/` holds the run facts and, for every run: case, variant, run
number, warm-up flag, correct and the reasons, total time, time spent waiting for
retries (excluded from the total), each tool call with its arguments and time,
token counts and the answer. Time per tool call is measured between the events
that Claude Code prints. Tenant ID, environment name and client ID are replaced by
placeholders. Read a file before committing it.
