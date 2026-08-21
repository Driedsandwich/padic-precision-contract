# Method note: quotient digits require source digits

## Statement

Let `p` be prime. Assume `p^k` divides an integer `R`, and suppose the only retained information about `R` is its residue modulo `p^n`. Without additional structural information, the quotient `R / p^k` is determined modulo `p^r` when

```text
n >= k + r.
```

The condition is sufficient and, in the information-theoretic sense used here, necessary.

## Why it is sufficient

If two integers `R` and `R'` agree modulo `p^n`, then their difference is divisible by `p^n`. After division by `p^k`, their quotients agree modulo `p^(n-k)`. Therefore `n-k >= r` guarantees agreement modulo `p^r`.

## Why one missing digit can create a false zero

Take `p = 3`, `n = 11`, `k = 11`, and request one quotient digit. The residues `R = 0` and `R' = 3^11` are indistinguishable modulo `3^11`, and both are divisible by `3^11`. Their quotients are `0` and `1` modulo `3`. A computation that stores only modulo `3^11` can therefore report a zero quotient digit even though the missing digit changes it.

Retaining the source residue modulo `3^12` removes this ambiguity for one quotient digit.

## Audit workflow

1. Name every derived quotient digit or obstruction coefficient.
2. Record the source modulus exponent `n`.
3. Record the divided power `k`.
4. Record the number of requested output digits `r`.
5. Confirm divisibility by `p^k` independently.
6. Reject the computation when `n < k + r`.
7. Store the contract and checker output with the computational result.

## Limits

The rule concerns what follows from a retained residue alone. Extra algebraic constraints may provide additional information, but those constraints must be stated and verified separately. Passing this audit is necessary for the declared quotient extraction; it is not sufficient for the correctness of the surrounding mathematics or implementation.
