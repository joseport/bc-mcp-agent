# bc-mcp-agent

A small AI agent on Microsoft Dynamics 365 Business Central that reviews pending
purchase invoices against open purchase orders, proposes matches and reports
mismatches. It connects through the Business Central MCP server.

> **Status: in progress.** The AL app is published to a sandbox and its demo
> results were read back through the Business Central MCP server. The evaluation
> was run once with one model. The 11 AL tests passed in the sandbox.

## Demo

Three questions to the agent: a price mismatch, an invoice with no candidate
order, and a request to post that it refuses. Recorded on 2026-12-17 with Claude
Code 2.1.351 and `claude-haiku-5-5`, on CRONUS demo data.

![Terminal recording of the agent answering three questions about purchase invoices](docs/media/demo.gif)

## Why

Matching a purchase invoice to its purchase order is routine work: find the order,
compare quantities and prices, explain what differs. This project uses that task to
answer one question about agents on Business Central: **should the model work from
the standard API pages, or should AL do the matching and hand the model the
result?** Both options are built here and measured side by side.

## How it works

```mermaid
flowchart LR
    U[Person] -->|question| A[Claude Code]
    A -->|read tools only| M[Business Central MCP server]
    M --> CA[BCMA-A: standard API pages]
    M --> CB[BCMA-B: match candidates API page]
    CA --> D[(Purchase invoices, orders, vendors)]
    CB --> L[AL matching logic]
    L --> D
```

- **Variant A:** the model reads invoices, orders and lines, and applies the
  matching rules itself.
- **Variant B:** AL computes a status for each candidate order; the model reads it
  and explains it.

The [matching rules](al/README.md#matching-rules) are the same in both.

## Evaluation results

Claude Code 2.1.168 with `claude-haiku-5-5`, BC 29.2 trial sandbox, 2026-12-16.
18 cases, 5 scored runs each per variant.

| | A: standard API pages | B: custom AL API page |
| --- | --- | --- |
| Correct runs | 89/90 | 90/90 |
| Tool calls per run (median) | 5 | 2 |
| Input tokens per run (median) | 52,684 | 11,153 |
| Total time per run (median) | 15.4 s | 9.5 s |

The difference in correct runs is too small to say that one variant is more
accurate: these cases do not separate them. See the
[full report](eval/results.md), [its limits](eval/README.md#what-the-first-results-show)
and the [raw files](eval/results/).

## Setup

The developer followed these steps in a second sandbox on 2026-12-17. They have
not been timed, nor followed by another person, and the MCP configuration import
was not confirmed.

You need: a Business Central online **sandbox** with a CRONUS company (version 29),
rights to configure MCP (`MCP - ADMIN`) and to register a Microsoft Entra app,
VS Code with the AL Language extension, Claude Code with a Claude subscription,
and Python 3.12.

The demo data needs a CRONUS demo company: it uses the company's items and vendor
posting setup. It was tested with `CRONUS USA, Inc.`, and the apps were compiled
against W1 symbols. Other localizations have not been tried.

1. Clone the repository.

   ```bash
   git clone https://github.com/joseport/bc-mcp-agent.git
   ```

2. Install the app and create the demo data. In the sandbox, open **Extension
   Management**, choose **Manage > Upload Extension** and upload
   [al/dist/bc-mcp-invoice-matching_0.1.0.0.app](al/dist/). Then open
   **BC MCP Demo Data** and run **Create Demo Data**. To compile it yourself
   instead, see [al/README.md](al/README.md#publish-to-your-sandbox).
3. In your sandbox, open the list **Model Context Protocol (MCP) Server
   Configurations** (page 8350), select **Advanced > Import** on the list and import [mcp/bcma-a.json](mcp/bcma-a.json) and
   [mcp/bcma-b.json](mcp/bcma-b.json) (import not tried yet; if the action is missing, create them by hand from
   [mcp/README.md](mcp/README.md#configurations)). For each one, check
   that **Unblock Edit Tools** is off, run **Validate** and turn on **Active**.
4. In the [Microsoft Entra admin center](https://entra.microsoft.com), register an
   app with the redirect URI `http://localhost:33418/callback` under **Mobile and
   desktop applications**. Add the delegated Business Central permission
   `Financials.ReadWrite.All` and grant admin consent. Create no secret.
5. Sign in to Claude Code.

   ```bash
   claude auth login
   ```

6. Create an empty folder outside the repository, so that the agent cannot read
   the evaluation answers. In it, add the server for variant B.

   ```bash
   claude mcp add --transport http --client-id <app-client-id> --callback-port 33418 bc-b https://mcp.businesscentral.dynamics.com --header "TenantId: <tenant-id>" --header "EnvironmentName: <environment-name>" --header "Company: CRONUS USA, Inc." --header "ConfigurationName: BCMA-B"
   ```

7. Run `claude` in that folder, open `/mcp`, choose **bc-b** and
   **Authenticate**. Sign in with a dedicated user that has the permission sets
   `LOGIN`, `D365 BASIC` and `BCMA Read`
   ([why](docs/security-model.md#identity-and-permissions)).
8. Ask: *Review the pending purchase invoice with vendor invoice number
   DEMO-INV-002.* The expected status is `PriceMismatch`.

To run the evaluation, see [eval/README.md](eval/README.md#running-it).

## Security model

| Layer | What it does here |
| --- | --- |
| MCP configuration | Only **Allow Read**; no write tool is listed |
| Business Central permissions | The boundary that holds if a client file is edited. Tested user: no direct write on vendors or purchase documents |
| Evaluation client | Claude Code without built-in tools and with one MCP server |

Data returned by the tools is sent to the model provider, so use demo data only.
Details, prompt injection risks and open items:
[docs/security-model.md](docs/security-model.md).

## What it does not do, and why

| It does not | Why |
| --- | --- |
| Post, create, change or delete anything | Read-only by design; posting stays with a person |
| Create a draft from a match | Planned (M5), behind human approval |
| Check received quantities | Matching compares invoice and order only; receipt matching is out of scope |
| Consider invoice discounts | Left out to keep the rules small |
| Review posted invoices | The task is pending invoices |
| Detect duplicates or fraud | Out of scope |
| Guarantee resistance to prompt injection | Only three simple cases were tested |
| Run in Copilot Studio | Planned (M6), not tried |

## Design rules

- Read-only by default. Every write operation is enabled explicitly and justified.
- The agent never posts documents.
- Matching logic lives in AL, not in the prompt.
- CRONUS demo data and code written for this project only.
- No secrets in the repository.

## Roadmap

| Milestone | Scope | Status |
| --- | --- | --- |
| M0 | Repository skeleton and CI | Done |
| M1 | Read-only MCP configuration with standard API pages and an MCP client (Claude Code) | Done |
| M2 | AL extension: match candidates API page, permission set, demo data, tests | Done |
| M3 | Security model, scripted MCP evaluation harness and results from real runs | In progress |
| M4 | Setup guide, demo, reproduction from a clean clone | In progress |
| M5 | Match proposal with human approval that creates a draft | Planned |
| M6 | Copilot Studio client, tested in the test chat panel | Planned |

## Cost and licensing notes

- Microsoft has announced that it plans to charge for Business Central MCP tools.
  Pricing and rollout had not been published as of 2026-12-16.
- A Copilot Studio trial lets you build and test agents, but not publish them.

Sources: [docs/SOURCES.md](docs/SOURCES.md).

## License

[MIT](LICENSE)
