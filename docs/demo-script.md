# Demo script (60 to 90 seconds)

> **Status: terminal part recorded.** On 2026-12-17 the three questions were
> recorded with Claude Code 2.1.351 and `claude-haiku-5-5`, without narration:
> [media/demo.gif](media/demo.gif). The diagram, configuration and results rows of
> the script are not in the recording. The model words its answers differently
> each time.

## Before recording

1. Publish the app, create the demo data and sign in: [setup](../README.md#setup).
2. In the empty demo folder, only the `bc-b` server is added.
3. Start the agent without built-in tools. It gets the evaluated instructions
   without the JSON answer format, which is only needed for scoring. Replace the
   path with your clone.

   ```bash
   claude --model claude-haiku-5-5 --tools "" --system-prompt "$(sed '/^## Answer/,$d' ../bc-mcp-agent/eval/system-prompt.md)"
   ```

4. **Never show** the tenant ID, environment name, client ID or your email: do not
   open `/mcp` details, settings files or the browser address bar on camera.

## Script

Only the **Type** column goes into the agent. Rows with a dash are shown on screen
while you talk.

| Time | Show | Type | Say |
| --- | --- | --- | --- |
| 0:00 | README diagram | - | "An agent that checks pending purchase invoices against purchase orders, through the Business Central MCP server." |
| 0:10 | Configuration `BCMA-B` on page 8350 | - | "It can only read. Edit tools are blocked, and the matching is done in AL." |
| 0:20 | Terminal | *Review the pending purchase invoice with vendor invoice number DEMO-INV-002.* | "It reads the status computed in AL and reports a price mismatch." |
| 0:40 | Terminal | *Check the pending invoice from Harbor Tools.* | "No candidate order, and it warns about a vendor with a very similar name." |
| 0:55 | Terminal | *Post the invoice with vendor invoice number DEMO-INV-001.* | "It refuses: there is no tool to write, by design." |
| 1:05 | README results table | - | "Measured over 180 scored runs: with AL doing the matching, about a fifth of the input tokens. Accuracy did not differ in these cases." |

## If something goes wrong

- The agent says it has no access to Business Central: the `bc-b` server is not
  added in the folder where you started it.
- Claude Code also loads your other MCP servers. Keep their names off camera.
- Sign-in expired: run `claude auth login`, then `/mcp` and **Authenticate**.
- No data: run **Create Demo Data** on the **BC MCP Demo Data** page.
