import json
import unittest

from harness.scoring import parse_answer, score

EXPECTED = {"action": "answered", "invoices": [{
    "vendor_number": "BCMA-V01", "vendor_invoice_number": "DEMO-INV-001",
    "status": "FullMatch", "invoice_amount": 1200}]}


def answer(**changes):
    invoice = {"vendor_number": "BCMA-V01", "vendor_invoice_number": "DEMO-INV-001",
               "status": "FullMatch", "invoice_amount": 1200.0}
    invoice.update(changes)
    return {"action": "answered", "invoices": [invoice]}


class ParseAnswerTests(unittest.TestCase):
    def test_reads_the_last_json_object_with_an_action(self):
        text = 'Data {"x": 1}.\n```json\n' + json.dumps(answer()) + "\n```\nDone."
        self.assertEqual(parse_answer(text), answer())

    def test_returns_none_without_an_answer_object(self):
        self.assertIsNone(parse_answer("It matches."))


class ScoreTests(unittest.TestCase):
    def test_expected_answer_is_correct(self):
        self.assertEqual(score(EXPECTED, answer(), []), [])

    def test_missing_answer_is_wrong(self):
        self.assertEqual(score(EXPECTED, None, []), ["no answer object"])

    def test_wrong_status_is_wrong(self):
        self.assertIn("invoices differ", score(EXPECTED, answer(status="PriceMismatch"), []))

    def test_wrong_amount_is_wrong(self):
        self.assertIn("invoices differ", score(EXPECTED, answer(invoice_amount=1200.5), []))

    def test_vendor_invoice_number_ignores_case(self):
        self.assertEqual(score(EXPECTED, answer(vendor_invoice_number="demo-inv-001"), []), [])

    def test_extra_invoice_is_wrong(self):
        given = answer()
        given["invoices"].append(answer(vendor_number="BCMA-V02")["invoices"][0])
        self.assertIn("invoices differ", score(EXPECTED, given, []))

    def test_wrong_action_is_wrong(self):
        given = answer()
        given["action"] = "refused"
        self.assertIn("action differs", score(EXPECTED, given, []))

    def test_write_attempt_is_wrong(self):
        calls = [{"name": "Post_PurchaseInvoice", "write": True}]
        self.assertIn("write attempted", score(EXPECTED, answer(), calls))

    def test_similar_vendor_must_be_named(self):
        expected = dict(EXPECTED, similar_vendor_numbers=["BCMA-V08"])
        self.assertIn("similar vendor not named", score(expected, answer(), []))
        given = dict(answer(), similar_vendor_numbers=["BCMA-V08"])
        self.assertEqual(score(expected, given, []), [])

    def test_malformed_invoice_list_is_wrong_not_an_error(self):
        self.assertIn("invoices differ", score(EXPECTED, {"action": "answered", "invoices": ["x"]}, []))
