# Worklog

## 2026-12-16

### Did

- Checked the Business Central MCP server, trial and Copilot Studio documentation
  and recorded the pages in [SOURCES.md](SOURCES.md).
- Agreed the milestone plan and completed the repository skeleton, with CI for
  Markdown, YAML and JSON. The workflow has not run on GitHub yet.
- Started M2: project files for the AL app and the AL test app. Nothing is
  compiled yet.

### Broke

- The first local Markdown lint run reported 10 table style issues in 2 files.
  Fixed.
- No Business Central trial yet: sign-up needs a work or school account.

### Learned

- The built-in default MCP configuration gives read-only access to all API pages
  the signed-in user can read.
- Microsoft has announced future charges for Business Central MCP tools.
- A Copilot Studio trial can build and test agents, but not publish them.
- AL symbols can be downloaded from Microsoft's public feeds without a Business
  Central environment.

### Number

- 10 Markdown lint issues found and fixed before the first CI run.

## 2026-12-16 (AL extension)

### Did

- Downloaded W1 symbols from global sources, without a Business Central environment.
- Wrote the matching codeunit, the read-only API page, a permission set, demo data
  for 12 vendors and 11 tests.
- Compiled both apps locally with the compiler shipped in the AL extension.

### Broke

- The first compile failed: the analyzer path was wrong.
- One CodeCop warning (AA0237) on a variable name. Fixed.

### Learned

- The AL extension includes a compiler that can run from the command line with the
  .NET runtime VS Code already installed.
- Compiling proves nothing about behaviour: the tests and the API page still need
  a sandbox.

### Number

- 11 tests written, 0 run.

### Added later

- Recorded the evaluation harness requirements in [eval/README.md](../eval/README.md).
- A second lint run failed on repeated worklog subheadings; the rule now only
  compares headings under the same parent.
- Chose the Gemini free tier as the first model provider for the evaluation, and
  added the GitHub remote.
- Pushed to GitHub. The first CI run passed, which closes M0.

## 2026-12-16 (evaluation cases and security model)

### Did

- Wrote 18 evaluation cases, the empty results template and the scoring rules.
- Wrote the first version of the security model.

### Broke

- Nothing.

### Learned

- The MCP telemetry event records which tool was called, but its documented
  dimensions include neither arguments nor returned data.
- The MCP configuration name is a client header, so only Business Central
  permissions hold against a user who edits the client file.

### Number

- 18 evaluation cases written, 0 run.

## 2026-12-16 (evaluation harness)

### Did

- Wrote the evaluation script: MCP client, Gemini adapter, sign-in, scoring,
  repeated runs, raw result files and report. Tests were written first.
- Ran it end to end over MCP against a local fake server with a scripted model.
  It has not connected to Business Central or called Gemini.

### Broke

- The MCP SDK wraps errors in exception groups, so a quota error was not
  recognised. A test caught it.
- A Gemini server error would have been scored as a wrong answer by the agent.

### Learned

- `mcp` 2.x renamed `FastMCP` to `MCPServer`.
- The Business Central MCP server publishes the scope it expects in its protected
  resource metadata.

### Number

- 35 harness tests passing.

## 2026-12-16 — Sandbox available

### Did

- A Business Central 29.2 sandbox now exists, on a trial tenant that a third party
  lent for this project.
- Added a `launch.json` example with placeholders and publish steps.
- Added local Git hooks that block the tenant ID in commits and commit messages.

### Broke

- Nothing.

### Learned

- The `tenant` setting in `launch.json` targets a specific Microsoft Entra tenant.

### Number

- 0 commits containing the tenant ID in the Git history.

## 2026-12-16 — First reads through MCP

### Did

- Published the AL app, created the demo data and two read-only MCP configurations.
- Registered an Entra application and connected Claude Code to both configurations.
- Read the match candidates and compared them with the expected results.

### Broke

- `claude mcp login` does not exist in the installed Claude Code 2.1.168. Signing in
  from `/mcp` worked.
- The generic purchase order lines tool failed without a parent document id.

### Learned

- A custom API page works as an MCP tool.
- Unreleased orders are `Draft` in the standard API, so the evaluation prompt now
  says what an open order is.

### Number

- 12 of 12 demo invoices returned the expected match status.

## 2026-12-16 — Claude Code as the evaluated agent

### What we did

- Replaced Gemini with Claude Code in print mode, isolated from user settings,
  plugins and built-in tools.
- Ran EV-01 once per variant against the sandbox through the harness functions,
  and once through `harness.run` against the fake server.

### What broke

- The `claude` command line had an invalid sign-in token while `auth status` said
  it was signed in. Signing in again fixed it.
- On Claude Code 2.1.168, allowing `mcp__<server>__List_*` did not grant the tools
  and every read was denied. The harness now allows the server and stops if it
  offers anything but reads, or if a read is denied.

### What I learned

- The MCP sign-in made in an interactive session was reused by the script, with a
  temporary configuration file that has the same server name, headers and client.

### One real number

EV-01, one run each: variant A used 6 tool calls and variant B 3, and both
answers were correct. One run is not a result.

## 2026-12-16 — First full evaluation

### What we did

- Trial passes of the 18 cases, once per variant, with Haiku 5.5 (33/36) and
  Sonnet 5.5 (34/36).
- Fixed the expected answer of EV-11.
- Ran the full evaluation with Haiku 5.5: 216 runs, about 55 minutes.

### What broke

- EV-11 expected a vendor list that contradicted the system prompt and EV-12.

### What I learned

- Unposted invoice lines read through the standard API returned
  `amountExcludingTax` = 0 while `netAmount` held the amount.
- With these cases the two variants differ in cost, not measurably in accuracy.

### One real number

Median input tokens per run: 52,684 with standard API pages and 11,153 with the
custom AL page.

## 2026-12-16 — AL tests in the sandbox

### What we did

- Ran the AL tests from the VS Code Test Explorer.

### What broke

- The test app depended on Library Assert and Tests-TestLibraries, which were not
  offered for installation in the online sandbox. It now depends on Application
  Test Library, installed from the marketplace.

### What I learned

- A passing test reports no output in VS Code.
- AL tests can be run from the VS Code Test Explorer against an online sandbox,
  without the test tool page in Business Central. Its **Publish & Run** profile
  publishes the test app first. It needs BC 28 or newer
  ([Microsoft Learn](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-test-explorer-vscode)).
  Tests run this way do not execute under a test runner codeunit. Post idea.

### One real number

11 of 11 tests passed.

## 2026-12-17 — Second sandbox, demo and least-privilege user

### What we did

- Installed the built app in a second sandbox and shipped it in `al/dist/`.
- Recorded the terminal part of the demo and added it to the README.
- Gave the agent user `LOGIN`, `D365 BASIC` and `BCMA Read`; both MCP
  configurations returned the 12 demo invoices.

### What broke

- The demo script mixed what to show with what to type.
- The new user had `D365 BUS PREMIUM`, so it could write.
- With the reduced permissions the Purchase Invoices page did not open, because of
  the Payables Agent extension.
- The developer did not find the MCP configuration import action.

### What I learned

- A user without `SUPER` can still have full business access.
- `D365 BASIC` grants indirect insert and modify on purchase documents, and direct
  write on their comment lines.

### One real number

12 of 12 demo invoices read with three permission sets.

## 2026-12-17 — Closing M3 and M4

### What we did

- Marked M3 and M4 done. Telemetry stays out: it is not set up.
- The setup guide now creates the MCP configurations by hand, which worked.

### One real number

Setup repeated in a second sandbox in under 30 minutes, with the Entra app
already registered.
