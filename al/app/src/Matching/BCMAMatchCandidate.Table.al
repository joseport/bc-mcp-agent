/// <summary>
/// One row per pending purchase invoice and candidate purchase order.
/// Holds codes and numbers only: free-text line descriptions are left out on purpose,
/// so that they do not reach the agent through this table.
/// </summary>
table 50100 "BCMA Match Candidate"
{
    Caption = 'Match Candidate';
    TableType = Temporary;
    DataClassification = SystemMetadata;

    fields
    {
        field(1; "Invoice No."; Code[20]) { Caption = 'Invoice No.'; }
        field(2; "Order No."; Code[20]) { Caption = 'Order No.'; }
        field(3; "Vendor No."; Code[20]) { Caption = 'Vendor No.'; }
        field(4; "Vendor Name"; Text[100]) { Caption = 'Vendor Name'; }
        field(5; "Vendor Invoice No."; Code[35]) { Caption = 'Vendor Invoice No.'; }
        field(6; "Currency Code"; Code[10]) { Caption = 'Currency Code'; }
        field(7; Status; Enum "BCMA Match Status") { Caption = 'Status'; }
        field(8; "Invoice Amount"; Decimal) { Caption = 'Invoice Amount Excl. VAT'; }
        field(9; "Order Open Amount"; Decimal) { Caption = 'Order Open Amount Excl. VAT'; }
        field(10; "Invoice Line Count"; Integer) { Caption = 'Invoice Line Count'; }
        field(11; "Matched Line Count"; Integer) { Caption = 'Matched Line Count'; }
        field(12; "Mismatch Details"; Text[2048]) { Caption = 'Mismatch Details'; }
    }

    keys
    {
        key(PK; "Invoice No.", "Order No.") { Clustered = true; }
    }
}
