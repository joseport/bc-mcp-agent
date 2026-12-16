# Evaluation

> **Status: the harness is tested offline only.** It has not connected to Business
> Central or called a model. There are no results yet.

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
- The model API key is an environment variable. Other settings go in `.env`, which
  is git-ignored.
- Raw results must not contain tokens, tenant IDs or environment names.

## Model provider

- First choice: the Gemini API free tier. Content sent on the free tier is used to
  improve Google's products, so only CRONUS and project demo data may be sent.
  See [pricing](https://ai.google.dev/gemini-api/docs/pricing).
- Rate limits depend on the model and project. Check them in Google AI Studio
  before planning the runs.
- Anthropic is a possible second provider. A Claude subscription and the Claude
  API are billed separately, although some plans include API credits. See
  [this help article](https://support.claude.com/en/articles/9876003-i-have-a-paid-claude-subscription-pro-max-team-or-enterprise-plans-why-do-i-have-to-pay-separately-to-use-the-claude-api-and-console).
- Results from different models are reported separately.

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

## Running it

Not yet verified against a tenant. Run from `eval/`.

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

1. Register a Microsoft Entra app: add the redirect URI `http://localhost` under
   **Mobile and desktop applications**, add the delegated Business Central
   permission `Financials.ReadWrite.All` and grant admin consent. Create no secret.
2. Copy `.env.example` to `.env` and fill it in.
3. Set `GEMINI_API_KEY` as an environment variable.
4. Run one variant. A browser opens for sign-in.

```bash
.venv/bin/python -m harness.run --variant b --cases EV-01
```

```bash
.venv/bin/python -m harness.report
```

`--server fake` replaces Business Central with a local stand-in, to try the model
without a tenant. Those files go to `results-fake/` and the report rejects them.

One sign-in token is used for each batch, so run a few cases at a time. A quota or
model service error stops the batch and keeps the completed runs. Check the
`error` field of the raw files before trusting a low hit rate.

## Raw files

Each file in `results/` holds the run facts and, for every run: case, variant, run
number, warm-up flag, correct and the reasons, total time, time spent waiting for
rate limits (excluded from the total), each tool call with its arguments and time,
token counts and the answer. Tenant ID, environment name, client ID and API key are
replaced by placeholders. Read a file before committing it.
