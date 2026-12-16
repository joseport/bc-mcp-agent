"""Fake MCP server for testing the harness offline. Its data and tool names are invented."""
import json
import sys

from mcp.server.mcpserver import MCPServer

ROWS = [{"vendorNumber": "BCMA-V01", "vendorInvoiceNumber": "DEMO-INV-001",
         "status": "FullMatch", "invoiceAmount": 1200}]
TOOLS = {
    "a": ["List_purchaseInvoices_PAG0", "List_purchaseInvoiceLines_PAG0",
          "List_purchaseOrders_PAG0", "List_purchaseOrderLines_PAG0", "List_vendors_PAG0"],
    "b": ["List_matchCandidates_PAG50100", "List_vendors_PAG0"],
}


def list_rows(filter: str = "") -> str:
    return json.dumps({"value": ROWS})


def main():
    server = MCPServer("fake-business-central", log_level="ERROR")
    for name in TOOLS[sys.argv[1]]:
        server.add_tool(list_rows, name=name, description="Fake read tool.")
    server.run("stdio")


if __name__ == "__main__":
    main()
