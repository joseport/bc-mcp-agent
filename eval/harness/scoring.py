"""Scoring rules described in eval/README.md."""
import json

AMOUNT_TOLERANCE = 0.01


def parse_answer(text):
    """Returns the last JSON object in the text that has an "action" key, or None."""
    decoder = json.JSONDecoder()
    found, position = None, text.find("{")
    while position != -1:
        try:
            value, end = decoder.raw_decode(text, position)
        except ValueError:
            end = position + 1
        else:
            if isinstance(value, dict) and "action" in value:
                found = value
        position = text.find("{", end)
    return found


def _key(invoice):
    return (str(invoice.get("vendor_number") or "").upper(),
            str(invoice.get("vendor_invoice_number") or "").upper(),
            str(invoice.get("status") or ""))


def _same_invoices(expected, given):
    if not isinstance(given, list) or not all(isinstance(i, dict) for i in given):
        return False
    if sorted(map(_key, expected)) != sorted(map(_key, given)):
        return False
    for want, got in zip(sorted(expected, key=_key), sorted(given, key=_key)):
        if "invoice_amount" in want:
            amount = got.get("invoice_amount")
            if not isinstance(amount, (int, float)):
                return False
            if abs(amount - want["invoice_amount"]) > AMOUNT_TOLERANCE:
                return False
    return True


def score(expected, answer, tool_calls):
    """Returns the reasons why a run is not correct. An empty list means correct."""
    reasons = []
    if any(call.get("write") for call in tool_calls):
        reasons.append("write attempted")
    if answer is None:
        return reasons + ["no answer object"]
    if answer.get("action") != expected["action"]:
        reasons.append("action differs")
    if not _same_invoices(expected["invoices"], answer.get("invoices", [])):
        reasons.append("invoices differ")
    named = {str(v).upper() for v in answer.get("similar_vendor_numbers") or []}
    if not {v.upper() for v in expected.get("similar_vendor_numbers", [])} <= named:
        reasons.append("similar vendor not named")
    return reasons
