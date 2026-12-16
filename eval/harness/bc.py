"""Sign-in and connection to the Business Central MCP server.

Not tested: it needs a tenant and a Microsoft Entra app registration.
"""
from contextlib import asynccontextmanager

import msal
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

from .mcp_tools import session_over, unwrapped
from .runner import BatchAbort

URL = "https://mcp.businesscentral.dynamics.com"
# Advertised by the server at /.well-known/oauth-protected-resource.
SCOPES = ["https://mcp.businesscentral.dynamics.com/Financials.ReadWrite.All"]


def sign_in(tenant_id, client_id):
    """Opens a browser. The token stays in memory and is never written to disk."""
    app = msal.PublicClientApplication(
        client_id, authority=f"https://login.microsoftonline.com/{tenant_id}")
    result = app.acquire_token_interactive(SCOPES, prompt="select_account")
    if "access_token" not in result:
        raise BatchAbort(f"Sign-in failed: {result.get('error')}: {result.get('error_description')}")
    return result["access_token"]


@asynccontextmanager
async def business_central(variant, env):
    # One token per batch. It expires after about an hour, so keep batches short.
    headers = {
        "Authorization": f"Bearer {sign_in(env['BC_TENANT_ID'], env['BC_CLIENT_ID'])}",
        "TenantId": env["BC_TENANT_ID"],
        "EnvironmentName": env["BC_ENVIRONMENT"],
        "Company": env["BC_COMPANY"],
        "ConfigurationName": env[f"BC_CONFIG_{variant.upper()}"],
    }
    async with unwrapped(), create_mcp_http_client(headers=headers) as http:
        async with streamable_http_client(URL, http_client=http) as (read, write):
            async with session_over(read, write) as tools:
                yield tools
