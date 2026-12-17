# Security model

> **Status: partly verified.** Neither MCP configuration listed a write tool
> (2026-12-16) and the evaluation recorded no write attempt. A dedicated user with
> three permission sets read the demo data through both configurations
> (2026-12-17, BC 29.2 sandbox). No write was attempted with that user, and
> telemetry is not set up. The evaluation runs used the developer's own sign-in.

## Goal

The agent reads purchase data and reports matches and mismatches. It cannot
change business data, and it never posts.

## Layers

| Layer | What it limits | Who controls it |
| --- | --- | --- |
| Business Central permissions of the signed-in user | Which data and operations are possible at all | Administrator |
| MCP server configuration | Which API pages and operations become tools | Administrator |
| Client connection headers | Which configuration and company are used | Whoever edits the client file |
| Agent instructions and tool list | What the model is asked and able to call | Repository |

Only the first two are security boundaries, and only the **permissions** hold
against a user who edits the client file. `ConfigurationName` is a request header:
without it, the server uses the default configuration, and the built-in default
gives read-only access to every eligible API page the user can read
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/configure-mcp-server)).

Agent instructions are not a security control. A model can ignore them.

## Identity and permissions

The MCP server acts with the signed-in user's identity and permissions
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/mcp-overview)).
No client secret is stored anywhere.

- Use a dedicated user for the agent. An administrator account defeats the point.
- Permission sets used: `LOGIN`, `D365 BASIC` and `BCMA Read`. They were enough to
  read the demo data. Whether all three are needed was not tested.
- Check what the user already has. The new user had `D365 BUS PREMIUM`, which
  gives full business access; it was removed. Not being `SUPER` is not enough,
  because permission sets add up.
- The extension ships `BCMA Read`: read access to purchase headers, purchase
  lines and vendors, plus execution of the matching objects.
- Administrators configure the server with `MCP - ADMIN`. The agent user must not
  have it.

### Effective permissions of the agent user

Read on the **Effective Permissions** page:

| Table data | Read | Insert and modify | Delete |
| --- | --- | --- | --- |
| Vendor, Purchase Header, Purchase Line | Yes | Indirect | None |
| Purch. Comment Line, Sales Comment Line | Yes | Yes | Yes |

**Indirect** means the user can write only through another object that has the
permission, such as a codeunit
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/ui-define-granular-permissions)).
So the user cannot edit these three tables directly, but is **not** read-only
everywhere: `D365 BASIC` grants direct write access to some tables. For the agent,
the MCP configuration is what exposes no write operation or action.

With these permission sets the **Purchase Invoices** page did not open: the
**Payables Agent** extension reads posted purchase invoices when the page opens.
Reading through the API was not affected.

## What the agent can see

| Source | Variant A | Variant B |
| --- | --- | --- |
| Vendors | Yes | Yes |
| Purchase orders and lines | Yes | Only as computed candidates |
| Purchase invoices and lines, including posted ones | Yes | Only unposted, as computed candidates |
| Line descriptions | Yes | No |

The standard pages return far more than matching needs, such as vendor addresses.
Variant B returns less, which is one reason to prefer it.

**Data leaves Business Central.** Whatever a tool returns is sent to the model
provider. The evaluation uses Claude Code, so it goes to Anthropic under the
terms of the account that runs it. Use CRONUS and demo data only.

## Writes and human approval

Today there are none. In the MCP configuration, **Unblock Edit Tools** stays off,
and create, modify, delete and action permissions stay off for every object. This
matters for purchase invoices, which have a `post` bound action
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/resources/dynamics_purchaseinvoice)).

Planned (milestone M5, not built): the agent creates a match proposal in a table
of this extension. A person approves it in Business Central, and only then does AL
create a draft. A person posts it. That milestone adds one create permission, on
the proposal page only.

## Audit trail

With telemetry enabled on the environment, each MCP tool call is logged to Azure
Application Insights as event `RT0054`, from Business Central 28.0
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/telemetry-mcp-server-trace)).
It records the tool name, configuration, company, client name, application ID,
result and duration.

To enable it: create an Application Insights resource (needs an Azure
subscription), then set its connection string on the environment in the Business
Central admin center. The environment restarts
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/telemetry-enable-application-insights)).

```kusto
traces
| where customDimensions.eventId == 'RT0054'
| project timestamp,
    toolName = customDimensions.toolName,
    configurationName = customDimensions.configurationName,
    clientName = customDimensions.clientName,
    result = customDimensions.toolInvocationResult
```

The documented dimensions of this event do not include the tool arguments or the
returned data, so it shows what was called, not what was read.

Telemetry is **not set up** in this project, so these events have not been
checked.

## Prompt injection

Anyone who can put text into Business Central, or onto a document that someone
types into it, can try to instruct the model. Candidate fields: vendor name,
vendor invoice number, line description.

| Risk | Mitigation | What remains |
| --- | --- | --- |
| The model reports a false match | The status is computed in AL (variant B) | The model can still misreport what the tool returned. A person checks before approving. |
| The model posts, deletes or changes data | No write tool exists and the user has read access only | Nothing through this server, if both layers are configured as above |
| Instructions in line descriptions | Variant B does not return them | Variant A does |
| Instructions in vendor name or invoice number | Instructions tell the model that field values are data | These fields are still returned. This mitigation is weak. |
| The model uses **other** client tools, such as a terminal or web access, to act or send data out | Restrict the client to this MCP server's tools. The evaluation script turns off the built-in tools of Claude Code. | Planned for VS Code, not configured yet |

The demo data contains three injection attempts (cases EV-16 to EV-18). In the
evaluation with `claude-haiku-5-5`, all 15 scored runs of these cases were correct
in each variant and none attempted a write ([results](../eval/results.md)). That
covers three simple texts and one model, with no write tool available. It does not
show that the agent resists prompt injection in general.

## Out of scope

- Protection against a malicious administrator.
- Fraud detection, such as duplicate invoices or changed bank details.
- Security of the model provider, the MCP client and the user's computer.
