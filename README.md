# Knapsack Blitz

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/shelbyxxx1/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/shelbyxxx1/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An original, exact 0/1 knapsack solver for Python 3.13, using only the standard library. Its adaptive SWAR engines pack an entire capacity or value DP into a Python integer, so shifts, arithmetic, and fieldwise maxima execute in native big-integer code. Capacity fields include a comparison guard bit; value fields use 64-bit offset remaining capacities with borrow-safe transitions and an impossible-state sentinel. Fast all-fit checks and per-weight top-value reduction avoid unnecessary work. When both DP dimensions are expensive and few items remain, density-ordered, include-first branch-and-bound uses exact integer fractional bounds and a fixed node budget, with an exact, dominance-pruned meet-in-the-middle fallback. Every item transition reads the previous packed state, preserving 0/1 semantics.

## Run

```sh
python3 main.py
```

The program reads the single `/input/<id>.in` file and writes one optimum per case to `/output/<id>.out`, with a final newline. It does not read standard input, use the network, or write into the repository. The output directory is created if absent and is never deleted or replaced. No installation or build step is needed.

For local testing, optional directory overrides are supported:

```sh
MAKEFUN_INPUT_DIR=/tmp/knapsack-input MAKEFUN_OUTPUT_DIR=/tmp/knapsack-output python3 main.py
```

Unset or empty overrides retain `/input` and `/output`. Input consists of `T`, then `N W` and `N` weight/value pairs for each case. Items with zero value or weight above the case capacity are ignored; all answers are exact integers.

## Entry

- Language: Python 3.13, standard library only (also tested on Python 3.12).
- License: MIT; see `LICENSE`.
- Freshness anchor: `9d9cc68dd9a6f997175a89ee7bf6d68a9872ef9c`.
- Freshness round: `34641117`.
- Tests and timing drivers are kept outside the entry repository.
