#!/usr/bin/env python3
"""Audit declared p-adic precision contracts.

The checker does not perform Hensel lifting. It verifies a minimal arithmetic
precondition: if a residue R is known modulo p^n and the computation needs
(R / p^k) modulo p^r, then n >= k + r is required unless additional
information is supplied outside this contract.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


class ContractError(ValueError):
    """Raised when a contract document is malformed."""


def _is_prime(value: int) -> bool:
    if value < 2:
        return False
    if value in (2, 3):
        return True
    if value % 2 == 0:
        return False
    divisor = 3
    while divisor * divisor <= value:
        if value % divisor == 0:
            return False
        divisor += 2
    return True


def _require_int(mapping: dict[str, Any], key: str, minimum: int) -> int:
    value = mapping.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ContractError(f"{key!r} must be an integer")
    if value < minimum:
        raise ContractError(f"{key!r} must be >= {minimum}")
    return value


@dataclass(frozen=True)
class Requirement:
    name: str
    source_modulus_exponent: int
    divide_by_exponent: int
    requested_output_digits: int
    divisibility_confirmed: bool

    @property
    def required_source_modulus_exponent(self) -> int:
        return self.divide_by_exponent + self.requested_output_digits

    @property
    def precision_margin(self) -> int:
        return self.source_modulus_exponent - self.required_source_modulus_exponent

    def audit(self) -> dict[str, Any]:
        precision_ok = self.precision_margin >= 0
        status = "PASS" if precision_ok and self.divisibility_confirmed else "FAIL"
        reasons: list[str] = []
        if not self.divisibility_confirmed:
            reasons.append("DIVISIBILITY_PRECONDITION_NOT_CONFIRMED")
        if not precision_ok:
            reasons.append("INSUFFICIENT_SOURCE_MODULUS")
        if not reasons:
            reasons.append("PRECISION_CONTRACT_SATISFIED")
        return {
            "name": self.name,
            "status": status,
            "source_modulus_exponent": self.source_modulus_exponent,
            "divide_by_exponent": self.divide_by_exponent,
            "requested_output_digits": self.requested_output_digits,
            "required_source_modulus_exponent": self.required_source_modulus_exponent,
            "precision_margin": self.precision_margin,
            "divisibility_confirmed": self.divisibility_confirmed,
            "reasons": reasons,
        }


def _parse_requirement(raw: Any, index: int) -> Requirement:
    if not isinstance(raw, dict):
        raise ContractError(f"requirements[{index}] must be an object")
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ContractError(f"requirements[{index}].name must be a non-empty string")
    divisibility = raw.get("divisibility_confirmed")
    if not isinstance(divisibility, bool):
        raise ContractError(
            f"requirements[{index}].divisibility_confirmed must be true or false"
        )
    return Requirement(
        name=name.strip(),
        source_modulus_exponent=_require_int(raw, "source_modulus_exponent", 0),
        divide_by_exponent=_require_int(raw, "divide_by_exponent", 0),
        requested_output_digits=_require_int(raw, "requested_output_digits", 1),
        divisibility_confirmed=divisibility,
    )


def audit_contract(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict):
        raise ContractError("contract document must be a JSON object")

    schema_version = document.get("schema_version")
    if schema_version != "1.0":
        raise ContractError("schema_version must be '1.0'")

    prime = _require_int(document, "prime", 2)
    if not _is_prime(prime):
        raise ContractError("prime must be a prime integer")

    raw_requirements = document.get("requirements")
    if not isinstance(raw_requirements, list) or not raw_requirements:
        raise ContractError("requirements must be a non-empty array")

    requirements = [
        _parse_requirement(raw, index) for index, raw in enumerate(raw_requirements)
    ]
    results = [requirement.audit() for requirement in requirements]
    overall = "PASS" if all(result["status"] == "PASS" for result in results) else "FAIL"
    return {
        "schema_version": "1.0",
        "prime": prime,
        "status": overall,
        "requirements": results,
        "summary": {
            "total": len(results),
            "passed": sum(result["status"] == "PASS" for result in results),
            "failed": sum(result["status"] == "FAIL" for result in results),
        },
    }


def load_contract(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ContractError(f"cannot read {path}: {exc}") from exc
    except (ValueError, RecursionError) as exc:
        # ValueError covers JSONDecodeError, UnicodeDecodeError and integers too long to convert.
        raise ContractError(f"invalid JSON in {path}: {exc}") from exc


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit whether declared p-adic source precision is sufficient."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    check = subparsers.add_parser("check", help="audit a JSON contract")
    check.add_argument("contract", type=Path, help="path to the contract JSON")
    check.add_argument(
        "--compact", action="store_true", help="emit compact JSON instead of indented JSON"
    )
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = _build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        report = audit_contract(load_contract(args.contract))
    except ContractError as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    if args.compact:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    else:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
