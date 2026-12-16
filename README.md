# bc-mcp-agent

A small AI agent on Microsoft Dynamics 365 Business Central that reviews pending
purchase invoices against open purchase orders, proposes matches and reports
mismatches. It connects through the Business Central MCP server.

> **Status: in progress.** The AL app is published to a sandbox and its demo
> results were read back through the Business Central MCP server. The evaluation
> was run once with one model. The AL tests have not been run.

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
[full report](eval/results.md) and [its limits](eval/README.md#what-the-first-results-show).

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
| M1 | Read-only MCP configuration with standard API pages and an MCP client (Claude Code) | In progress |
| M2 | AL extension: match candidates API page, permission set, demo data, tests | In progress |
| M3 | Security model, scripted MCP evaluation harness and results from real runs | In progress |
| M4 | Setup guide, demo, reproduction from a clean clone | Planned |
| M5 | Match proposal with human approval that creates a draft | Planned |
| M6 | Copilot Studio client, tested in the test chat panel | Planned |

## Cost and licensing notes

- Microsoft has announced that it plans to charge for Business Central MCP tools.
  Pricing and rollout had not been published as of 2026-12-16.
- A Copilot Studio trial lets you build and test agents, but not publish them.

Sources: [docs/SOURCES.md](docs/SOURCES.md).

## License

[MIT](LICENSE)
