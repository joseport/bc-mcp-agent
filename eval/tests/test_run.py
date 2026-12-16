import json
import tempfile
import unittest
from pathlib import Path

from harness.run import ResultFile, check_settings, read_env_file

FULL = {"GEMINI_API_KEY": "k", "BC_TENANT_ID": "tid-1", "BC_ENVIRONMENT": "MySandbox",
        "BC_COMPANY": "CRONUS", "BC_CLIENT_ID": "cid-1", "BC_CONFIG_A": "A", "BC_CONFIG_B": "B",
        "BC_VERSION": "29.2", "TENANT_TYPE": "trial sandbox"}


class SettingsTests(unittest.TestCase):
    def test_reads_an_env_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, ".env")
            path.write_text('# comment\nA=1\nB="two words"\n\nC=\n')
            self.assertEqual(read_env_file(path), {"A": "1", "B": "two words", "C": ""})
            self.assertEqual(read_env_file(Path(folder, "absent")), {})

    def test_names_every_missing_value(self):
        with self.assertRaisesRegex(SystemExit, "BC_TENANT_ID.*TENANT_TYPE"):
            check_settings("bc", "a", 6, {k: v for k, v in FULL.items()
                                          if k not in ("BC_TENANT_ID", "TENANT_TYPE")})

    def test_needs_five_scored_runs_against_business_central(self):
        with self.assertRaisesRegex(SystemExit, "at least 6"):
            check_settings("bc", "a", 5, FULL)
        check_settings("bc", "a", 6, FULL)

    def test_the_fake_server_needs_only_the_model_key(self):
        check_settings("fake", "b", 1, {"GEMINI_API_KEY": "k"})


class ResultFileTests(unittest.TestCase):
    def test_writes_after_every_run_without_private_values(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "r.json")
            results = ResultFile(path, {"server": "bc"}, {"tid-1": "<tenant>"})

            results.save({"error": "no access to tid-1"})

            self.assertEqual(json.loads(path.read_text()),
                             {"meta": {"server": "bc"}, "runs": [{"error": "no access to <tenant>"}]})
