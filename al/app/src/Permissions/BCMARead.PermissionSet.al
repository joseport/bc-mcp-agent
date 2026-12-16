/// <summary>
/// Read access for the matching logic and the vendor lookup. It grants no write access to any
/// business table. Base sign-in, standard API and MCP permissions are assigned separately and
/// still have to be confirmed in a sandbox.
/// </summary>
permissionset 50100 "BCMA Read"
{
    Caption = 'BC MCP Matching - Read';
    Assignable = true;

    Permissions =
        tabledata "Purchase Header" = R,
        tabledata "Purchase Line" = R,
        tabledata Vendor = R,
        tabledata "BCMA Match Candidate" = RIMD,
        table "BCMA Match Candidate" = X,
        codeunit "BCMA Invoice Matcher" = X,
        page "BCMA Match Candidates API" = X;
}
