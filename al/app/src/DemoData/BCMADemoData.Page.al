page 50101 "BCMA Demo Data"
{
    PageType = Card;
    Caption = 'BC MCP Demo Data';
    ApplicationArea = All;
    UsageCategory = Administration;

    layout
    {
        area(Content)
        {
            group(General)
            {
                field(Explanation; ExplanationTxt)
                {
                    ShowCaption = false;
                    MultiLine = true;
                    Editable = false;
                    ToolTip = 'Specifies what the action on this page does.';
                }
            }
        }
    }

    actions
    {
        area(Processing)
        {
            action(CreateDemoData)
            {
                Caption = 'Create Demo Data';
                ToolTip = 'Creates the demo vendors, purchase orders and purchase invoices used by the evaluation.';
                Image = Create;

                trigger OnAction()
                var
                    DemoData: Codeunit "BCMA Demo Data";
                begin
                    DemoData.Create();
                    Message(CreatedMsg);
                end;
            }
        }
        area(Promoted)
        {
            actionref(CreateDemoData_Promoted; CreateDemoData) { }
        }
    }

    var
        ExplanationTxt: Label 'Creates demo vendors (BCMA-V01 to BCMA-V12) with purchase orders and invoices. Sandbox only.';
        CreatedMsg: Label 'Demo data created.';
}
