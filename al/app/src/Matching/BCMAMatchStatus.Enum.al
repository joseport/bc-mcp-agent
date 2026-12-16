enum 50100 "BCMA Match Status"
{
    Extensible = false;

    value(0; FullMatch) { Caption = 'Full Match'; }
    value(1; PartialMatch) { Caption = 'Partial Match'; }
    value(2; PriceMismatch) { Caption = 'Price Mismatch'; }
    value(3; QuantityMismatch) { Caption = 'Quantity Mismatch'; }
    value(4; LineNotOnOrder) { Caption = 'Line Not On Order'; }
    value(5; NoCandidate) { Caption = 'No Candidate'; }
    value(6; IncompleteInvoice) { Caption = 'Incomplete Invoice'; }
}
