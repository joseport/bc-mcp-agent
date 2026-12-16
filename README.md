# bc-mcp-agent

A small AI agent on Microsoft Dynamics 365 Business Central that reviews pending
purchase invoices against open purchase orders, proposes matches and reports
mismatches. It connects through the Business Central MCP server.

> **Status: in progress.** The AL apps compile and the evaluation harness passes
> its offline tests. Nothing has been published or tested against a Business
> Central environment yet.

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
| M1 | Read-only MCP configuration with standard API pages, VS Code client | Planned |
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
