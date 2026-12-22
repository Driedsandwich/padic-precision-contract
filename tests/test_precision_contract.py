from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from precision_contract import ContractError, audit_contract  # noqa: E402


class PrecisionContractTests(unittest.TestCase):
    def test_one_digit_short_fails(self) -> None:
        report = audit_contract(
            {
                "schema_version": "1.0",
                "prime": 3,
                "requirements": [
                    {
                        "name": "next_digit",
                        "source_modulus_exponent": 11,
                        "divide_by_exponent": 11,
                        "requested_output_digits": 1,
                        "divisibility_confirmed": True,
                    }
                ],
            }
        )
        self.assertEqual(report["status"], "FAIL")
        item = report["requirements"][0]
        self.assertEqual(item["required_source_modulus_exponent"], 12)
        self.assertEqual(item["precision_margin"], -1)
        self.assertIn("INSUFFICIENT_SOURCE_MODULUS", item["reasons"])

    def test_exact_threshold_passes(self) -> None:
        report = audit_contract(
            {
                "schema_version": "1.0",
                "prime": 3,
                "requirements": [
                    {
                        "name": "next_digit",
                        "source_modulus_exponent": 12,
                        "divide_by_exponent": 11,
                        "requested_output_digits": 1,
                        "divisibility_confirmed": True,
                    }
                ],
            }
        )
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["requirements"][0]["precision_margin"], 0)

    def test_multiple_output_digits(self) -> None:
        report = audit_contract(
            {
                "schema_version": "1.0",
                "prime": 5,
                "requirements": [
                    {
                        "name": "two_digits",
                        "source_modulus_exponent": 8,
                        "divide_by_exponent": 6,
                        "requested_output_digits": 2,
                        "divisibility_confirmed": True,
                    }
                ],
            }
        )
        self.assertEqual(report["status"], "PASS")

    def test_unconfirmed_divisibility_fails(self) -> None:
        report = audit_contract(
            {
                "schema_version": "1.0",
                "prime": 3,
                "requirements": [
                    {
                        "name": "unsafe_division",
                        "source_modulus_exponent": 20,
                        "divide_by_exponent": 5,
                        "requested_output_digits": 1,
                        "divisibility_confirmed": False,
                    }
                ],
            }
        )
        self.assertEqual(report["status"], "FAIL")
        self.assertIn(
            "DIVISIBILITY_PRECONDITION_NOT_CONFIRMED",
            report["requirements"][0]["reasons"],
        )

    def test_composite_prime_is_rejected(self) -> None:
        with self.assertRaises(ContractError):
            audit_contract(
                {
                    "schema_version": "1.0",
                    "prime": 9,
                    "requirements": [
                        {
                            "name": "bad_prime",
                            "source_modulus_exponent": 2,
                            "divide_by_exponent": 1,
                            "requested_output_digits": 1,
                            "divisibility_confirmed": True,
                        }
                    ],
                }
            )

    def test_cli_exit_codes(self) -> None:
        failing = {
            "schema_version": "1.0",
            "prime": 3,
            "requirements": [
                {
                    "name": "short",
                    "source_modulus_exponent": 4,
                    "divide_by_exponent": 4,
                    "requested_output_digits": 1,
                    "divisibility_confirmed": True,
                }
            ],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "contract.json"
            path.write_text(json.dumps(failing), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(ROOT / "precision_contract.py"), "check", str(path)],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(json.loads(completed.stdout)["status"], "FAIL")

    def test_unreadable_json_is_a_contract_error(self) -> None:
        cases = {
            "not UTF-8": b'\xff\xfe{"schema_version": "1.0"}',
            "nested too deeply": b"[" * 200_000,
            "integer too long": b'{"schema_version": "1.0", "prime": ' + b"7" * 5000 + b"}",
            "cut short": b'{"schema_version": ',
        }
        for name, body in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "contract.json"
                path.write_bytes(body)
                completed = subprocess.run(
                    [sys.executable, str(ROOT / "precision_contract.py"), "check", str(path)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(completed.returncode, 2, completed.stderr[-200:])
                self.assertEqual(json.loads(completed.stderr)["status"], "ERROR")


if __name__ == "__main__":
    unittest.main()
