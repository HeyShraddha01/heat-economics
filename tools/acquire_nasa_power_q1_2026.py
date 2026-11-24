"""Acquire only the missing NASA POWER Jan–Mar 2026 regional responses."""

from __future__ import annotations

import argparse

from ingest.nasa_power_acquisition import POWER_ROOT, acquire_nasa_power_q1_2026


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", default=str(POWER_ROOT))
    args = parser.parse_args()
    result = acquire_nasa_power_q1_2026(args.source_dir)
    print(
        f"verified {result['verified_requests']}/{result['expected_requests']} "
        f"NASA POWER responses for {result['increment']}"
    )


if __name__ == "__main__":
    main()
