"""Cost per asset and self-hosting breakeven for Homework 1 (standard library only)."""

import argparse
import math
import statistics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rate-per-hour", type=float, required=True, help="GPU USD/h")
    parser.add_argument("--t-start", type=float, required=True, help="startup, s")
    parser.add_argument("--t-ready", type=float, required=True, help="model load, s")
    parser.add_argument("--gen", type=float, nargs="+", required=True, help="s/asset")
    parser.add_argument("--api-price", type=float, help="hosted API USD per asset")
    parser.add_argument("--n", type=int, default=1000, help="assets for projection")
    args = parser.parse_args()

    rate = args.rate_per_hour / 3600
    median = statistics.median(args.gen)
    fixed = rate * (args.t_start + args.t_ready)
    marginal = rate * median

    print(f"Median generation time: {median:.4f} s")
    print(f"Fixed cost per run F: ${fixed:.4f}")
    print(f"Marginal cost per asset c: ${marginal:.6f}")
    print(f"Cost per asset at N={args.n}: ${marginal + fixed / args.n:.5f}")
    if args.api_price is None:
        return
    if args.api_price <= marginal:
        print("No breakeven: the API price is not above the marginal cost.")
    else:
        breakeven = math.ceil(fixed / (args.api_price - marginal))
        print(f"Breakeven: {breakeven} assets per run")


if __name__ == "__main__":
    main()
