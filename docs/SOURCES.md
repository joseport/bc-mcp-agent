# Sources

Pages fetched and checked on **2026-12-16**.

## Business Central

- [MCP overview](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/mcp-overview)
- [Configure the MCP server](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/configure-mcp-server)
- [Connect from Visual Studio Code](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/use-mcp-server-in-vscode)
- [Connect from non-Microsoft hosts](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/use-mcp-server-non-microsoft)
- [Create agents in Copilot Studio](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/create-agent-in-copilot-studio)
- [MCP server tool call telemetry](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/telemetry-mcp-server-trace)
- [Turn environment telemetry on or off](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/telemetry-enable-application-insights)
- [API page type](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-api-pagetype)
- [Trial FAQ](https://learn.microsoft.com/en-us/dynamics365/business-central/trial-faq)
- [Launch JSON file](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-json-launch-file)

API v2.0 resources, read from the documentation source repository
([MicrosoftDocs/dynamics365smb-devitpro-pb](https://github.com/MicrosoftDocs/dynamics365smb-devitpro-pb)):

- [purchaseInvoice](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/resources/dynamics_purchaseinvoice)
- [purchaseInvoiceLine](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/resources/dynamics_purchaseinvoiceline)
- [purchaseOrderLine](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/resources/dynamics_purchaseorderline)

## Copilot Studio

- [Get access to Copilot Studio](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-licensing-subscriptions)

## Where the documentation disagrees

Checked on the same date; to be confirmed against a real sandbox.

| Topic | Conflict |
| --- | --- |
| Headers in GitHub Copilot CLI | The overview says `EnvironmentName` can be omitted; the non-Microsoft hosts page says it is required. |
| Headers in Copilot Studio | The overview says `TenantId` is required; the configuration and Copilot Studio pages say it is not. |
| Headers in VS Code | The configuration page lists three omittable headers; the VS Code page lists four (it includes `ConfigurationName`, which is optional for every host). |

## MCP server sign-in metadata

- [Protected resource metadata](https://mcp.businesscentral.dynamics.com/.well-known/oauth-protected-resource):
  public endpoint that lists the scope the evaluation script requests.

## Claude Code

Checked on 2026-12-16 against Claude Code 2.1.168.

- [CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Run Claude Code programmatically](https://code.claude.com/docs/en/headless)
- [MCP](https://code.claude.com/docs/en/mcp)
- [Permissions](https://code.claude.com/docs/en/permissions)
- [Environment variables](https://code.claude.com/docs/en/env-vars)

## AL testing

Checked on 2026-12-16.

- [Testing the application](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-testing-application)
- [Run AL tests from Visual Studio Code](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-test-explorer-vscode)
- [Install and run the Test Toolkit](https://learn.microsoft.com/en-us/training/modules/introduction-test-automation/3-install-run-test-toolkit)

## Permissions

Checked on 2026-12-17.

- [Assign permissions to users and groups](https://learn.microsoft.com/en-us/dynamics365/business-central/ui-define-granular-permissions)
