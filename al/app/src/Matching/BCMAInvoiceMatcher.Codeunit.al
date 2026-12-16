/// <summary>
/// Compares pending purchase invoices with open purchase orders of the same vendor and currency.
/// Lines are grouped by type, number, variant and unit of measure. Prices are compared as
/// net unit amounts excluding VAT. Nothing is written to the database.
/// </summary>
codeunit 50100 "BCMA Invoice Matcher"
{
    Access = Public;

    var
        TempInvoiceLine: Record "Purchase Line" temporary;
        TempOrderLine: Record "Purchase Line" temporary;
        MissingOnOrderTxt: Label '%1 %2: not on the order. ', Locked = true;
        QuantityTxt: Label '%1 %2: invoiced quantity %3 exceeds open order quantity %4. ', Locked = true;
        PriceTxt: Label '%1 %2: invoice unit amount %3 differs from order unit amount %4. ', Locked = true;
        NoLinesTxt: Label 'The invoice has no lines with a quantity. ', Locked = true;
        NoOrderTxt: Label 'No open purchase order of this vendor, in this currency, contains any invoiced line. ', Locked = true;
        NoVendorInvoiceNoTxt: Label 'Vendor invoice number is missing. ', Locked = true;

    /// <summary>
    /// Largest accepted difference between invoice and order unit amounts, in percent.
    /// </summary>
    procedure PriceTolerancePct(): Decimal
    begin
        exit(1);
    end;

    /// <summary>
    /// Adds the candidates for every unposted purchase invoice within the filters of PurchaseHeader.
    /// </summary>
    procedure FindCandidates(var PurchaseHeader: Record "Purchase Header"; var Candidate: Record "BCMA Match Candidate" temporary)
    var
        InvoiceHeader: Record "Purchase Header";
    begin
        InvoiceHeader.CopyFilters(PurchaseHeader);
        InvoiceHeader.SetRange("Document Type", InvoiceHeader."Document Type"::Invoice);
        if InvoiceHeader.FindSet() then
            repeat
                AddCandidates(InvoiceHeader, Candidate);
            until InvoiceHeader.Next() = 0;
    end;

    local procedure AddCandidates(InvoiceHeader: Record "Purchase Header"; var Candidate: Record "BCMA Match Candidate" temporary)
    var
        OrderHeader: Record "Purchase Header";
        Found: Boolean;
    begin
        LoadLines(InvoiceHeader, false, TempInvoiceLine);
        InitCandidate(InvoiceHeader, Candidate);

        if TempInvoiceLine.IsEmpty() then begin
            InsertWithoutOrder(Candidate, Candidate.Status::IncompleteInvoice, NoLinesTxt);
            exit;
        end;

        OrderHeader.SetRange("Document Type", OrderHeader."Document Type"::Order);
        OrderHeader.SetRange("Buy-from Vendor No.", InvoiceHeader."Buy-from Vendor No.");
        OrderHeader.SetRange("Currency Code", InvoiceHeader."Currency Code");
        if OrderHeader.FindSet() then
            repeat
                LoadLines(OrderHeader, true, TempOrderLine);
                InitCandidate(InvoiceHeader, Candidate);
                if Compare(Candidate) then begin
                    Candidate."Order No." := OrderHeader."No.";
                    AppendMissingData(Candidate);
                    Candidate.Insert();
                    Found := true;
                end;
            until OrderHeader.Next() = 0;

        if not Found then begin
            InitCandidate(InvoiceHeader, Candidate);
            InsertWithoutOrder(Candidate, Candidate.Status::NoCandidate, NoOrderTxt);
        end;
    end;

    local procedure InitCandidate(InvoiceHeader: Record "Purchase Header"; var Candidate: Record "BCMA Match Candidate" temporary)
    begin
        Candidate.Init();
        Candidate."Invoice No." := InvoiceHeader."No.";
        Candidate."Order No." := '';
        Candidate."Vendor No." := InvoiceHeader."Buy-from Vendor No.";
        Candidate."Vendor Name" := InvoiceHeader."Buy-from Vendor Name";
        Candidate."Vendor Invoice No." := InvoiceHeader."Vendor Invoice No.";
        Candidate."Currency Code" := InvoiceHeader."Currency Code";

        TempInvoiceLine.Reset();
        Candidate."Invoice Line Count" := TempInvoiceLine.Count();
        if TempInvoiceLine.FindSet() then
            repeat
                Candidate."Invoice Amount" += TempInvoiceLine."Line Amount";
            until TempInvoiceLine.Next() = 0;
    end;

    local procedure InsertWithoutOrder(var Candidate: Record "BCMA Match Candidate" temporary; Status: Enum "BCMA Match Status"; Details: Text)
    begin
        Candidate.Status := Status;
        Candidate."Mismatch Details" := CopyStr(Details, 1, MaxStrLen(Candidate."Mismatch Details"));
        AppendMissingData(Candidate);
        Candidate.Insert();
    end;

    local procedure AppendMissingData(var Candidate: Record "BCMA Match Candidate" temporary)
    begin
        if Candidate."Vendor Invoice No." = '' then
            AppendDetail(Candidate, NoVendorInvoiceNoTxt);
    end;

    local procedure AppendDetail(var Candidate: Record "BCMA Match Candidate" temporary; Detail: Text)
    begin
        Candidate."Mismatch Details" := CopyStr(Candidate."Mismatch Details" + Detail, 1, MaxStrLen(Candidate."Mismatch Details"));
    end;

    /// <summary>
    /// Returns false when the order shares no line with the invoice.
    /// </summary>
    local procedure Compare(var Candidate: Record "BCMA Match Candidate" temporary): Boolean
    var
        InvoiceUnitAmount: Decimal;
        OrderUnitAmount: Decimal;
        HasMissingLine: Boolean;
        HasQuantityMismatch: Boolean;
        HasPriceMismatch: Boolean;
        IsPartial: Boolean;
    begin
        TempOrderLine.Reset();
        if TempOrderLine.FindSet() then
            repeat
                Candidate."Order Open Amount" += TempOrderLine."Line Amount";
            until TempOrderLine.Next() = 0;

        TempInvoiceLine.Reset();
        TempInvoiceLine.FindSet();
        repeat
            if not FindSameLine(TempOrderLine, TempInvoiceLine) then begin
                HasMissingLine := true;
                AppendDetail(Candidate, StrSubstNo(MissingOnOrderTxt, TempInvoiceLine.Type, TempInvoiceLine."No."));
            end else begin
                Candidate."Matched Line Count" += 1;
                if TempInvoiceLine.Quantity > TempOrderLine.Quantity then begin
                    HasQuantityMismatch := true;
                    AppendDetail(Candidate, StrSubstNo(QuantityTxt, TempInvoiceLine.Type, TempInvoiceLine."No.",
                        Format(TempInvoiceLine.Quantity, 0, 9), Format(TempOrderLine.Quantity, 0, 9)));
                end;
                if TempInvoiceLine.Quantity < TempOrderLine.Quantity then
                    IsPartial := true;
                InvoiceUnitAmount := TempInvoiceLine."Line Amount" / TempInvoiceLine.Quantity;
                OrderUnitAmount := TempOrderLine."Line Amount" / TempOrderLine.Quantity;
                if Abs(InvoiceUnitAmount - OrderUnitAmount) > Abs(OrderUnitAmount) * PriceTolerancePct() / 100 then begin
                    HasPriceMismatch := true;
                    AppendDetail(Candidate, StrSubstNo(PriceTxt, TempInvoiceLine.Type, TempInvoiceLine."No.",
                        Format(Round(InvoiceUnitAmount, 0.00001), 0, 9), Format(Round(OrderUnitAmount, 0.00001), 0, 9)));
                end;
            end;
        until TempInvoiceLine.Next() = 0;

        if Candidate."Matched Line Count" = 0 then
            exit(false);

        TempOrderLine.Reset();
        if TempOrderLine.Count() > Candidate."Matched Line Count" then
            IsPartial := true;

        // Most severe first; "Mismatch Details" lists every finding.
        case true of
            HasMissingLine:
                Candidate.Status := Candidate.Status::LineNotOnOrder;
            HasQuantityMismatch:
                Candidate.Status := Candidate.Status::QuantityMismatch;
            HasPriceMismatch:
                Candidate.Status := Candidate.Status::PriceMismatch;
            IsPartial:
                Candidate.Status := Candidate.Status::PartialMatch;
            else
                Candidate.Status := Candidate.Status::FullMatch;
        end;
        exit(true);
    end;

    /// <summary>
    /// Fills Buffer with one line per type, number, variant and unit of measure.
    /// Order lines keep only the quantity that has not been invoiced yet.
    /// </summary>
    local procedure LoadLines(Header: Record "Purchase Header"; OpenQuantityOnly: Boolean; var Buffer: Record "Purchase Line" temporary)
    var
        PurchaseLine: Record "Purchase Line";
        Quantity: Decimal;
        Amount: Decimal;
    begin
        Buffer.Reset();
        Buffer.DeleteAll();

        PurchaseLine.SetRange("Document Type", Header."Document Type");
        PurchaseLine.SetRange("Document No.", Header."No.");
        PurchaseLine.SetFilter(Type, '<>%1', PurchaseLine.Type::" ");
        PurchaseLine.SetFilter(Quantity, '>0');
        if not PurchaseLine.FindSet() then
            exit;
        repeat
            Quantity := PurchaseLine.Quantity;
            if OpenQuantityOnly then
                Quantity -= PurchaseLine."Quantity Invoiced";
            if Quantity > 0 then begin
                Amount := PurchaseLine."Line Amount" * Quantity / PurchaseLine.Quantity;
                if Header."Prices Including VAT" then
                    Amount := Amount / (1 + PurchaseLine."VAT %" / 100);

                if FindSameLine(Buffer, PurchaseLine) then begin
                    Buffer.Quantity += Quantity;
                    Buffer."Line Amount" += Amount;
                    Buffer.Modify();
                end else begin
                    Buffer := PurchaseLine;
                    Buffer.Quantity := Quantity;
                    Buffer."Line Amount" := Amount;
                    Buffer.Insert();
                end;
            end;
        until PurchaseLine.Next() = 0;
    end;

    local procedure FindSameLine(var Buffer: Record "Purchase Line" temporary; Line: Record "Purchase Line"): Boolean
    begin
        Buffer.Reset();
        Buffer.SetRange(Type, Line.Type);
        Buffer.SetRange("No.", Line."No.");
        Buffer.SetRange("Variant Code", Line."Variant Code");
        Buffer.SetRange("Unit of Measure Code", Line."Unit of Measure Code");
        exit(Buffer.FindFirst());
    end;
}
