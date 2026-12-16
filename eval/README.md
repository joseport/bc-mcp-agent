# Evaluation

> **Status: planned.** No harness, cases or results exist yet.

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
- A script is not a Microsoft MCP host, so it needs a Microsoft Entra app
  registration (public client, delegated `Financials.ReadWrite.All`, no secret).
  See [non-Microsoft hosts](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/use-mcp-server-non-microsoft).
- The model API key stays in `.env`, which is git-ignored.
- Raw results must not contain tokens, tenant IDs or environment names.
