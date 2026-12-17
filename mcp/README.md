# MCP configuration

> **Status: working in a sandbox.** Checked on 2026-12-16 with Business Central 29.2
> and Claude Code as the client.

## Configurations

Both are read-only: only **Allow Read** is selected, **Unblock Edit Tools** is off
and **Validate** reported no warnings.

| Configuration | API pages | Purpose |
| --- | --- | --- |
| `BCMA-A` | Vendors (30010), purchase invoices (30042) and lines (30047), purchase orders (30066) and lines (30067) | The model does the matching |
| `BCMA-B` | BCMA Match Candidates API (50100), vendors (30010) | AL does the matching |

## Exported files

[bcma-a.json](bcma-a.json) and [bcma-b.json](bcma-b.json) are the unmodified exports
(**Advanced > Export**). They hold no tenant, environment, company or user data.

Microsoft documents an **Advanced > Import** action
([source](https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/ai/configure-mcp-server#export-and-import-mcp-server-configurations)),
but the developer did not find it in the sandbox. Creating the two configurations
by hand from the table above worked (2026-12-17).

## Tools the server exposes

| Configuration | Tool |
| --- | --- |
| `BCMA-A` | `List_Vendors_PAG30010` |
| `BCMA-A` | `List_PurchaseInvoices_PAG30042` |
| `BCMA-A` | `List_PurchaseInvoiceLines_PAG30047` |
| `BCMA-A` | `List_PurchaseInvoiceLinesOfPurchaseInvoice_PAG30047` |
| `BCMA-A` | `List_PurchaseOrders_PAG30066` |
| `BCMA-A` | `List_PurchaseOrderLines_PAG30067` |
| `BCMA-A` | `List_PurchaseOrderLinesOfPurchaseOrder_PAG30067` |
| `BCMA-B` | `List_MatchCandidates_PAG50100` |
| `BCMA-B` | `List_Vendors_PAG30010` |

## Observed behaviour

- A custom API page can be added to a configuration and is exposed as a tool.
- No create, modify, delete or action tool is listed. Some tool descriptions still
  say that they support full CRUD operations.
- `List_PurchaseOrderLines_PAG30067` returned an error when called without a line or
  document id. The `OfPurchaseOrder` variant takes the order id.
- Unreleased orders and invoices have the status `Draft`.
- The match status is returned as its caption, for example `Full Match`.
- On 2026-12-16 the purchase invoice lines of two unposted invoices returned
  `amountExcludingTax` = 0, while `netAmount` held the line amount. The cause has
  not been investigated. Use `netAmount` or the header total.
- Text that tries to instruct the agent (vendor name, line description) reaches the
  client unchanged.
