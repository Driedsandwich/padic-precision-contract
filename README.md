# p-adic precision contract checker

A small, dependency-free audit tool for a recurring failure mode in computer-assisted p-adic work: deriving quotient digits from a residue that was stored at an insufficient modulus.

## Core contract

Suppose an integer residue `R` is known modulo `p^n`, and divisibility by `p^k` has already been established. To determine

```text
(R / p^k) mod p^r
```

from that residue information alone, require

```text
n >= k + r.
```

The checker records this requirement explicitly and fails closed when the declared source precision or divisibility precondition is insufficient.

## Run

Python 3.11 or later is recommended. Only the standard library is used.

```bash
python precision_contract.py check examples/one_digit_short.json
python precision_contract.py check examples/sufficient.json
```

Exit codes:

- `0`: every declared requirement passes;
- `1`: the document is valid, but at least one requirement fails;
- `2`: the document is malformed or unreadable.

## Contract format

```json
{
  "schema_version": "1.0",
  "prime": 3,
  "requirements": [
    {
      "name": "next_obstruction_digit",
      "source_modulus_exponent": 12,
      "divide_by_exponent": 11,
      "requested_output_digits": 1,
      "divisibility_confirmed": true
    }
  ]
}
```

For this example, the required source exponent is `11 + 1 = 12`, so the contract passes with zero spare digits.

## Test

```bash
python -m unittest discover -s tests -v
```

## Scope

This tool audits declared precision dependencies. It does not compute p-adic lifts, prove divisibility, inspect arbitrary source code, establish mathematical novelty, or validate a complete proof. See `METHOD_NOTE.md` and `CLAIM_BOUNDARIES.md`.

## License

This repository is licensed under the MIT License. See `LICENSE`.

## AI-assisted development

This utility and its documentation were developed with AI assistance. A human repository owner approved the selected release scope and the decision to publish. The implementation was checked with the included test suite and an explicit claim-boundary review.

