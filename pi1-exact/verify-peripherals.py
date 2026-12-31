#!/usr/bin/env python3
"""Bounded qtest checks against Pi1 measurements and documented rules."""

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
    "--output", type=Path, default=root / "pi1-exact/results/peripherals.json"
)
args = parser.parse_args()
binary = args.qemu.resolve()
cases = []
traffic = []


def check(name, observed, expected, basis):
    cases.append(
        {
            "name": name,
            "observed": observed,
            "expected": expected,
            "passed": observed == expected,
            "basis": basis,
        }
    )


with tempfile.TemporaryDirectory(prefix="pi1-qtest-", dir="/tmp") as tmp:
    qmp_path = str(Path(tmp) / "qmp.sock")
    command = [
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
        f"unix:{qmp_path},server=on,wait=off",
    ]
    with (Path(tmp) / "stderr.log").open("wb") as errors:
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors
        )
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        pending = b""
        irq_levels = {}

        def request(line):
            global pending
            traffic.append("> " + line)
            process.stdin.write((line + "\n").encode())
            process.stdin.flush()
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                if b"\n" not in pending:
                    if not selector.select(0.1):
                        continue
                    chunk = os.read(process.stdout.fileno(), 4096)
                    if not chunk:
                        raise RuntimeError("QEMU stopped during qtest")
                    pending += chunk
                while b"\n" in pending:
                    data, pending = pending.split(b"\n", 1)
                    reply = data.decode()
                    traffic.append("< " + reply)
                    if reply.startswith("IRQ "):
                        _, state, number = reply.split()
                        irq_levels[int(number)] = state == "raise"
                    elif reply.startswith("OK"):
                        parts = reply.split()
                        return int(parts[1], 0) if len(parts) > 1 else None
                    else:
                        raise RuntimeError(reply)
            raise TimeoutError(line)

        def read(address):
            return request(f"readl {address:#x}")

        def write(address, value):
            request(f"writel {address:#x} {value:#x}")

        def level(bank, number, value):
            request(
                f"set_irq_in /machine/soc/peripherals/ic {bank}-irq {number} {value}"
            )

        qmp = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        qmp.settimeout(3)
        try:
            deadline = time.monotonic() + 3
            while not Path(qmp_path).exists():
                if process.poll() is not None:
                    detail = (Path(tmp) / "stderr.log").read_text(errors="replace")
                    raise RuntimeError(f"QEMU exited before opening QMP. {detail}")
                if time.monotonic() > deadline:
                    raise TimeoutError("QMP socket")
                time.sleep(0.02)
            qmp.connect(qmp_path)
            stream = qmp.makefile("rwb", buffering=0)
            json.loads(stream.readline())

            def qmp_command(name):
                stream.write((json.dumps({"execute": name}) + "\n").encode())
                while True:
                    result = json.loads(stream.readline())
                    if "error" in result:
                        raise RuntimeError(result)
                    if "return" in result:
                        return result["return"]

            qmp_command("qmp_capabilities")
            ic = 0x2000B200
            timer = 0x20003000
            masks = [0x00140C08, 0x03266503, 0x06]
            for bank, mask in enumerate(masks):
                enable, disable = ic + 0x10 + bank * 4, ic + 0x1C + bank * 4
                check(
                    f"IRQ bank {bank} reset read alias",
                    read(disable),
                    read(enable),
                    "hardware equal alias / documented reset zero",
                )
                write(enable, mask)
                check(
                    f"IRQ bank {bank} measured-mask read alias",
                    read(disable),
                    mask,
                    "native 64/64 samples equal",
                )
                extra = 0x80 if bank == 2 else 0x80000000
                write(enable, extra)
                check(
                    f"IRQ bank {bank} W1S preserves other bits",
                    read(enable),
                    mask | extra,
                    "BCM2835 manual section 7.5",
                )
                write(disable, extra)
                check(
                    f"IRQ bank {bank} W1C preserves other bits",
                    read(enable),
                    mask,
                    "BCM2835 manual section 7.5",
                )
                write(disable, 0xFFFFFFFF)

            duplicates = [7, 9, 10, 18, 19, 53, 54, 55, 56, 57, 62]
            for source in range(64):
                bank, bit = divmod(source, 32)
                level("gpu", source, 1)
                check(
                    f"GPU {source} masked pending",
                    read(ic + 4 + bank * 4),
                    0,
                    "manual: masked sources absent from pending",
                )
                write(ic + 0x10 + bank * 4, 1 << bit)
                check(
                    f"GPU {source} enabled pending",
                    read(ic + 4 + bank * 4),
                    1 << bit,
                    "manual section 7.5",
                )
                expected = (
                    1 << (10 + duplicates.index(source))
                    if source in duplicates
                    else 1 << (8 + bank)
                )
                check(
                    f"GPU {source} basic pending",
                    read(ic),
                    expected,
                    "manual: duplicated sources excluded from summary bits 8/9; hardware UART source 57",
                )
                write(ic + 0x1C + bank * 4, 1 << bit)
                check(
                    f"GPU {source} disabled pending",
                    read(ic + 4 + bank * 4),
                    0,
                    "manual section 7.5",
                )
                level("gpu", source, 0)

            for source in range(8):
                level("arm", source, 1)
                check(f"ARM {source} masked pending", read(ic), 0, "manual section 7.5")
                write(ic + 0x18, 1 << source)
                check(
                    f"ARM {source} enabled pending",
                    read(ic),
                    1 << source,
                    "manual section 7.5",
                )
                write(ic + 0x24, 1 << source)
                level("arm", source, 0)

            # Check source routing independently of IRQ masks, in this guest only.
            request("irq_intercept_out /machine/soc/peripherals sysbus-irq")
            for bank, source, fiq_source in [
                ("gpu", 9, 9),
                ("gpu", 57, 57),
                ("arm", 1, 65),
            ]:
                write(ic + 0x0C, 0x80 | fiq_source)
                level(bank, source, 1)
                check(
                    f"FIQ {fiq_source} raw source routing",
                    irq_levels.get(1, False),
                    True,
                    "manual section 7.5: independent FIQ selector",
                )
                check(
                    f"FIQ {fiq_source} IRQ remains masked",
                    irq_levels.get(0, False),
                    False,
                    "IRQ enable masks remain zero",
                )
                level(bank, source, 0)
                check(
                    f"FIQ {fiq_source} source lowers",
                    irq_levels.get(1, False),
                    False,
                    "level-sensitive source",
                )
            write(ic + 0x0C, 0)

            request("clock_step 100000")
            check(
                "Timer 1 MHz qtest counter",
                read(timer + 4),
                100,
                "manual section 12 / independent qtest virtual clock",
            )
            for channel in [1, 3]:
                now = read(timer + 4)
                write(ic + 0x10, 1 << channel)
                write(timer + 0x0C + 4 * channel, now + 10)
                request("clock_step 9000")
                check(
                    f"Timer {channel} before compare",
                    read(timer) & (1 << channel),
                    0,
                    "manual: compare equality",
                )
                request("clock_step 1000")
                check(
                    f"Timer {channel} at compare",
                    read(timer) & (1 << channel),
                    1 << channel,
                    "manual: compare equality",
                )
                check(
                    f"Timer {channel} IRQ pending",
                    read(ic + 4),
                    1 << channel,
                    "documented timer GPU IRQ channel",
                )
                write(timer, 1 << channel)
                check(
                    f"Timer {channel} W1C deasserts",
                    read(ic + 4),
                    0,
                    "manual: CS write-one-to-clear",
                )
                write(ic + 0x1C, 1 << channel)

            # A timer armed before reset must not survive into the next device state.
            now = read(timer + 4)
            write(timer + 0x10, now + 20)
            qmp_command("system_reset")
            request("clock_step 20000")
            check(
                "Timer reset cancels prior compare event",
                read(timer),
                0,
                "device-reset contract; hardware cold boot is not directly compared",
            )
        finally:
            qmp.close()
            selector.close()
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    report = {
        "command": command,
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "cases": cases,
        "passed": sum(c["passed"] for c in cases),
        "failed": sum(not c["passed"] for c in cases),
        "stderr": (Path(tmp) / "stderr.log").read_text(errors="replace"),
    }
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    args.output.with_suffix(".protocol.log").write_text("\n".join(traffic) + "\n")
    print(f"{report['passed']} passed, {report['failed']} failed")
    for case in cases:
        if not case["passed"]:
            print(
                case["name"],
                "observed=",
                case["observed"],
                "expected=",
                case["expected"],
            )
    raise SystemExit(int(report["failed"] != 0))
