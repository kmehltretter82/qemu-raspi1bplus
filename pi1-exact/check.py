#!/usr/bin/env python3
"""Rebuild the bare-metal probes and run all Pi 1 B+ regression checks."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--qemu", type=Path, default=HERE.parent / "build-pi1b/qemu-system-arm"
    )
    binary = parser.parse_args().qemu.resolve(strict=True)

    def run(script, *args):
        subprocess.run(
            [sys.executable, HERE / script, "--qemu", binary, *args], check=True
        )

    def read_report(path):
        return json.loads(path.read_text())

    subprocess.run(["sh", HERE / "build-probes.sh"], check=True)
    run("verify.py")
    cpu = read_report(RESULTS / "verification.json")
    run("verify-peripherals.py")
    peripherals = read_report(RESULTS / "peripherals.json")
    checks = 0
    scenarios = [
        (state, channel, start)
        for start in (100, 2**32 - 5)
        for state in ("armed", "latched")
        for channel in range(4)
    ]
    scenarios.append(("irq-only", 1, 100))
    for state, channel, start in scenarios:
        report = RESULTS / f"migration-{state}-c{channel}-t{start}.json"
        print(f"{state}, channel {channel}, start {start} us", flush=True)
        run(
            "verify-migration.py",
            "--scenario",
            state,
            "--channel",
            str(channel),
            "--start-us",
            str(start),
            "--output",
            report,
        )
        result = read_report(report)
        if result["binary_sha256"] != cpu["binary_sha256"]:
            raise SystemExit("QEMU binary changed during the tests")
        checks += result["passed"]

    if peripherals["binary_sha256"] != cpu["binary_sha256"]:
        raise SystemExit("QEMU binary changed during the tests")
    totals = (len(cpu["runs"]), peripherals["passed"], checks)
    if totals != (24, 303, 174):
        raise SystemExit(f"Unexpected coverage {totals}")
    print("PASS  24 CPU/mailbox runs, 303 peripheral checks, 174 migration checks")


if __name__ == "__main__":
    main()
