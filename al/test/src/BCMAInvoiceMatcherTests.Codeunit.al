codeunit 50150 "BCMA Invoice Matcher Tests"
{
    Subtype = Test;
    TestPermissions = Disabled;

    var
        LibraryPurchase: Codeunit "Library - Purchase";
        LibraryInventory: Codeunit "Library - Inventory";
        Assert: Codeunit "Library Assert";

    [Test]
    procedure SameLinesGiveFullMatch()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        // [GIVEN] An order and an invoice with the same item, quantity and cost
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 100);

        // [WHEN] Candidates are searched
        FindFor(Invoice, TempCandidate);

        // [THEN] The order is a full match
        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::FullMatch);
        Assert.AreEqual(1000, TempCandidate."Invoice Amount", 'Invoice amount');
        Assert.AreEqual(1000, TempCandidate."Order Open Amount", 'Order open amount');
    end;

    [Test]
    procedure PriceWithinToleranceGivesFullMatch()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 101);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::FullMatch);
    end;

    [Test]
    procedure PriceAboveToleranceGivesPriceMismatch()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 102);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::PriceMismatch);
    end;

    [Test]
    procedure LargerQuantityGivesQuantityMismatch()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 12, 100);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::QuantityMismatch);
    end;

    [Test]
    procedure SplitInvoiceLinesAreAddedUp()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 4, 100);
        AddLine(Invoice, ItemNo, 6, 100);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::FullMatch);
    end;

    [Test]
    procedure SmallerQuantityGivesPartialMatch()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 4, 100);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::PartialMatch);
    end;

    [Test]
    procedure ExtraInvoiceItemGivesLineNotOnOrder()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 100);
        AddLine(Invoice, LibraryInventory.CreateItemNo(), 1, 5);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::LineNotOnOrder);
        Assert.AreEqual(2, TempCandidate."Invoice Line Count", 'Invoice lines');
        Assert.AreEqual(1, TempCandidate."Matched Line Count", 'Matched lines');
    end;

    [Test]
    procedure OrderOfAnotherVendorIsNotACandidate()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        LibraryPurchase.CreatePurchHeader(Order, Order."Document Type"::Order, LibraryPurchase.CreateVendorNo());
        LibraryPurchase.CreatePurchHeader(Invoice, Invoice."Document Type"::Invoice, LibraryPurchase.CreateVendorNo());
        AddLine(Order, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 100);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, '', TempCandidate.Status::NoCandidate);
    end;

    [Test]
    procedure InvoiceWithoutLinesIsIncomplete()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
    begin
        CreateDocuments(Order, Invoice);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, '', TempCandidate.Status::IncompleteInvoice);
    end;

    [Test]
    procedure MissingVendorInvoiceNoIsReported()
    var
        Order: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(Order, Invoice);
        Invoice."Vendor Invoice No." := '';
        Invoice.Modify();
        AddLine(Order, ItemNo, 1, 100);
        AddLine(Invoice, ItemNo, 1, 100);

        FindFor(Invoice, TempCandidate);

        AssertSingle(TempCandidate, Order."No.", TempCandidate.Status::FullMatch);
        Assert.IsTrue(StrPos(TempCandidate."Mismatch Details", 'Vendor invoice number is missing') > 0, 'Missing number detail');
    end;

    [Test]
    procedure EverySimilarOrderIsReturned()
    var
        FirstOrder: Record "Purchase Header";
        SecondOrder: Record "Purchase Header";
        Invoice: Record "Purchase Header";
        TempCandidate: Record "BCMA Match Candidate" temporary;
        ItemNo: Code[20];
    begin
        ItemNo := LibraryInventory.CreateItemNo();
        CreateDocuments(FirstOrder, Invoice);
        LibraryPurchase.CreatePurchHeader(SecondOrder, SecondOrder."Document Type"::Order, Invoice."Buy-from Vendor No.");
        AddLine(FirstOrder, ItemNo, 10, 100);
        AddLine(SecondOrder, ItemNo, 10, 100);
        AddLine(Invoice, ItemNo, 10, 100);

        FindFor(Invoice, TempCandidate);

        Assert.RecordCount(TempCandidate, 2);
    end;

    local procedure CreateDocuments(var Order: Record "Purchase Header"; var Invoice: Record "Purchase Header")
    var
        VendorNo: Code[20];
    begin
        VendorNo := LibraryPurchase.CreateVendorNo();
        LibraryPurchase.CreatePurchHeader(Order, Order."Document Type"::Order, VendorNo);
        LibraryPurchase.CreatePurchHeader(Invoice, Invoice."Document Type"::Invoice, VendorNo);
    end;

    local procedure AddLine(Header: Record "Purchase Header"; ItemNo: Code[20]; Quantity: Decimal; UnitCost: Decimal)
    var
        Line: Record "Purchase Line";
    begin
        LibraryPurchase.CreatePurchaseLine(Line, Header, Line.Type::Item, ItemNo, Quantity);
        Line.Validate("Direct Unit Cost", UnitCost);
        Line.Modify(true);
    end;

    local procedure FindFor(Invoice: Record "Purchase Header"; var Candidate: Record "BCMA Match Candidate" temporary)
    var
        PurchaseHeader: Record "Purchase Header";
        InvoiceMatcher: Codeunit "BCMA Invoice Matcher";
    begin
        PurchaseHeader.SetRange("No.", Invoice."No.");
        InvoiceMatcher.FindCandidates(PurchaseHeader, Candidate);
    end;

    local procedure AssertSingle(var Candidate: Record "BCMA Match Candidate" temporary; OrderNo: Code[20]; Status: Enum "BCMA Match Status")
    begin
        Assert.RecordCount(Candidate, 1);
        Candidate.FindFirst();
        Assert.AreEqual(OrderNo, Candidate."Order No.", 'Order No.');
        Assert.AreEqual(Status, Candidate.Status, 'Status');
    end;
}
