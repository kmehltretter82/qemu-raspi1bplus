#!/usr/bin/env python3
"""Pi 1 migration checks, with explicit equal qtest virtual clocks."""

import argparse
import hashlib
import json
import os
import selectors
import socket
import subprocess
import tempfile
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--qemu", type=Path, default=root / "build-pi1b/qemu-system-arm")
parser.add_argument(
    "--output", type=Path, default=root / "pi1-exact/results/migration.json"
)
parser.add_argument(
    "--scenario", choices=["armed", "latched", "irq-only"], default="armed"
)
parser.add_argument("--channel", type=int, choices=range(4), default=1)
parser.add_argument("--start-us", type=int, default=100)
args = parser.parse_args()
binary = args.qemu.resolve()
traffic = []
cases = []


class Guest:
    def __init__(self, path, name, incoming=False):
        self.name = name
        self.buffer = b""
        self.levels = {}
        self.errors = (path / (name + ".stderr")).open("wb")
        endpoint = path / (name + ".qmp")
        self.command = [
            str(binary),
            "-M",
            "raspi1bplus",
            "-accel",
            "qtest",
            "-display",
            "none",
            "-serial",
            "null",
            "-monitor",
            "none",
            "-qtest",
            "stdio",
            "-qtest-log",
            "/dev/null",
            "-qmp",
            f"unix:{endpoint},server=on,wait=off",
        ]
        if incoming:
            self.command += ["-incoming", "defer"]
        self.process = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.errors,
        )
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.settimeout(5)
        self.qmp = None
        try:
            end = time.monotonic() + 5
            while not endpoint.exists():
                if self.process.poll() is not None:
                    raise RuntimeError(f"{name} exited before opening QMP")
                if time.monotonic() > end:
                    raise TimeoutError("QMP listener")
                time.sleep(0.02)
            self.socket.connect(str(endpoint))
            self.qmp = self.socket.makefile("rwb", buffering=0)
            json.loads(self.qmp.readline())
            self.control("qmp_capabilities")
        except BaseException:
            self.close()
            raise

    def control(self, name, arguments=None):
        request = {"execute": name}
        if arguments is not None:
            request["arguments"] = arguments
        traffic.append(self.name + " QMP > " + json.dumps(request))
        self.qmp.write((json.dumps(request) + "\n").encode())
        while True:
            response = json.loads(self.qmp.readline())
            traffic.append(self.name + " QMP < " + json.dumps(response))
            if "error" in response:
                raise RuntimeError(response)
            if "return" in response:
                return response["return"]

    def request(self, line):
        traffic.append(self.name + " qtest > " + line)
        self.process.stdin.write((line + "\n").encode())
        self.process.stdin.flush()
        end = time.monotonic() + 5
        while time.monotonic() < end:
            while b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)
                response = line.decode()
                traffic.append(self.name + " qtest < " + response)
                if response.startswith("IRQ "):
                    _, level, number = response.split()
                    self.levels[int(number)] = level == "raise"
                elif response.startswith("OK"):
                    parts = response.split()
                    return int(parts[1], 0) if len(parts) > 1 else None
                else:
                    raise RuntimeError(response)
            if self.selector.select(0.1):
                data = os.read(self.process.stdout.fileno(), 4096)
                if not data:
                    raise EOFError("qtest")
                self.buffer += data
        raise TimeoutError(line)

    def read(self, address):
        return self.request(f"readl {address:#x}")

    def write(self, address, value):
        self.request(f"writel {address:#x} {value:#x}")

    def close(self):
        if self.qmp is not None:
            self.qmp.close()
        self.socket.close()
        self.selector.close()
        self.process.terminate()
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.errors.close()


def check(name, observed, expected):
    cases.append(
        {
            "name": name,
            "observed": observed,
            "expected": expected,
            "passed": observed == expected,
        }
    )


commands = []
error = None
with tempfile.TemporaryDirectory(prefix="pi1-migration-", dir="/tmp") as temporary:
    path = Path(temporary)
    source = destination = None
    try:
        source = Guest(path, "source")
        destination = Guest(path, "destination", True)
        commands = [source.command, destination.command]
        timer = 0x20003000
        ic = 0x2000B200
        mask = 1 << args.channel
        compare = (args.start_us + 10) & 0xFFFFFFFF
        compare_address = timer + 0x0C + 4 * args.channel
        if not source.control("query-status")["running"]:
            raise RuntimeError("Harness requires enabled virtual timers on source")
        for guest in [source, destination]:
            guest.request("irq_intercept_out /machine/soc/peripherals sysbus-irq")
            guest.request("clock_step " + str(args.start_us * 1000))
        if args.scenario == "irq-only":
            source.write(ic + 0x14, 1 << 25)
            source.request("set_irq_in /machine/soc/peripherals/ic gpu-irq 57 1")
            source.write(ic + 0x0C, 0x89)
            source.request("set_irq_in /machine/soc/peripherals/ic gpu-irq 9 1")
        else:
            source.write(ic + 0x10, mask)
            source.write(compare_address, compare)
            if args.scenario == "latched":
                for guest in [source, destination]:
                    guest.request("clock_step 10000")
            check(
                "source timer state before migration",
                source.read(timer),
                mask if args.scenario == "latched" else 0,
            )
        endpoint = "unix:" + str(path / "migration.sock")
        destination.control("migrate-incoming", {"uri": endpoint})
        source.control("migrate", {"uri": endpoint})
        end = time.monotonic() + 20
        while time.monotonic() < end:
            state = source.control("query-migrate")
            if state["status"] == "completed":
                break
            if state["status"] == "failed":
                raise RuntimeError(state)
            time.sleep(0.05)
        else:
            raise TimeoutError("migration completion")
        if not destination.control("query-status")["running"]:
            raise RuntimeError(
                "Harness requires enabled virtual timers after migration"
            )
        if args.scenario == "irq-only":
            check("destination GPU IRQ pending", destination.read(ic + 8), 1 << 25)
            check("destination basic UART duplicate", destination.read(ic), 1 << 19)
            check(
                "destination CPU IRQ output restored",
                destination.levels.get(0, False),
                True,
            )
            check(
                "destination CPU FIQ output restored",
                destination.levels.get(1, False),
                True,
            )
            destination.write(ic + 0x20, 1 << 25)
            check(
                "destination masked IRQ lowers", destination.levels.get(0, False), False
            )
            destination.write(ic + 0x0C, 0)
            check(
                "destination disabled FIQ lowers",
                destination.levels.get(1, False),
                False,
            )
        else:
            start = args.start_us + (10 if args.scenario == "latched" else 0)
            check(
                "destination explicit qtest clock",
                destination.read(timer + 4),
                start & 0xFFFFFFFF,
            )
            check("destination counter high", destination.read(timer + 8), start >> 32)
            check(
                "destination compare register",
                destination.read(compare_address),
                compare,
            )
            check(
                "destination timer state",
                destination.read(timer),
                mask if args.scenario == "latched" else 0,
            )
            check("destination IRQ enable preserved", destination.read(ic + 0x10), mask)
            if args.scenario == "armed":
                destination.request("clock_step 9000")
                check("destination before deadline", destination.read(timer), 0)
                destination.request("clock_step 1000")
                check("destination at deadline", destination.read(timer) & mask, mask)
            check(
                "destination timer IRQ pending", destination.read(ic + 4) & mask, mask
            )
            check("destination CPU IRQ output", destination.levels.get(0, False), True)
            destination.write(timer, mask)
            check(
                "destination W1C lowers CPU IRQ",
                destination.levels.get(0, False),
                False,
            )
            if args.scenario == "latched":
                destination.request("clock_step 100000")
                check(
                    "destination acknowledged latch stays clear",
                    destination.read(timer),
                    0,
                )
    except (OSError, EOFError, RuntimeError, ValueError, KeyError) as exception:
        error = repr(exception)
    finally:
        for guest in [source, destination]:
            if guest is not None:
                guest.close()
    report = {
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "commands": commands,
        "scenario": args.scenario,
        "channel": args.channel,
        "start_us": args.start_us,
        "scope": "QEMU migration contract",
        "clock_control": f"Both qtest clocks start at {args.start_us} us before scenario steps",
        "cases": cases,
        "passed": sum(c["passed"] for c in cases),
        "failed": sum(not c["passed"] for c in cases),
        "error": error,
        "stderr": {
            p.name: p.read_text(errors="replace") for p in path.glob("*.stderr")
        },
    }
args.output.parent.mkdir(exist_ok=True, parents=True)
args.output.write_text(json.dumps(report, indent=2) + "\n")
args.output.with_suffix(".protocol.log").write_text("\n".join(traffic) + "\n")
print(
    "Migration:", report["passed"], "passed,", report["failed"], "failed, error=", error
)
for case in cases:
    if not case["passed"]:
        print(case["name"], case["observed"], "expected", case["expected"])
raise SystemExit(int(bool(report["failed"] or error)))
