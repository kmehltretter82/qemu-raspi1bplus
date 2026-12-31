#!/usr/bin/env python3
"""Run bounded CPU and read-only mailbox probes against the local fork."""

import argparse
import hashlib
import json
import re
import selectors
import subprocess
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--qemu", type=Path, default=root / "build-pi1b/qemu-system-arm")
args = parser.parse_args()
binary = args.qemu.resolve()
out = root / "pi1-exact/results"
out.mkdir(exist_ok=True)
report = {
    "version": subprocess.check_output(
        [str(binary), "--version"], text=True
    ).splitlines()[0],
    "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
    "runs": [],
}
tests = [
    ("registers", "cpu-registers/probe.elf", "PROBE_COMPLETE"),
    ("extra", "cpu-extra/probe-extra.elf", "EXTRA_PROBE_COMPLETE"),
    ("instructions", "cpu-extra/cpu-instructions.elf", "INSTRUCTIONS_COMPLETE"),
    ("vfp", "cpu-extra/cpu-vfp.elf", "VFP_COMPLETE"),
    ("atomic", "cpu-extra/cpu-atomic-flags.elf", "FLAGS_ATOMIC_COMPLETE"),
    ("mailbox", "mailbox-probe.elf", "MAILBOX_PROBE_COMPLETE"),
]
failed = False
reference = json.loads((root / "pi1-exact/hardware.json").read_text())
hardware_registers = reference["registers"]
hardware_extra = reference["extra"]
if len(hardware_registers) != 15 or len(hardware_extra) != 5:
    raise ValueError("Incomplete ARM1176 hardware reference")
for machine in ["raspi1bplus", "raspi1b", "raspi1ap", "raspi0"]:
    for name, image, marker in tests:
        command = [
            str(binary),
            "-M",
            machine,
            "-m",
            "512M",
            "-accel",
            "tcg",
            "-kernel",
            str(root / "pi1-exact" / image),
            "-display",
            "none",
            "-serial",
            "stdio",
            "-monitor",
            "none",
            "-no-reboot",
        ]
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        data = b""
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline and marker.encode() not in data:
            if selector.select(0.2):
                chunk = process.stdout.read1(65536)
                if not chunk:
                    break
                data += chunk
        process.terminate()
        try:
            tail, _ = process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            tail, _ = process.communicate()
        selector.close()
        text = (data + tail).decode(errors="replace")
        (out / f"{machine}-{name}.log").write_text(text)
        success = marker in text
        run = {
            "machine": machine,
            "test": name,
            "command": command,
            "complete": success,
        }
        if name == "registers":
            run["registers"] = dict(
                re.findall(r"([A-Z][A-Z0-9_]*)=0x([0-9a-fA-F]{8})", text)
            )
            success &= run["registers"].get("CTR") == "1d152152"
            run["hardware_matches"] = {
                key: run["registers"].get(key) == value.lower()
                for key, value in hardware_registers.items()
            }
            success &= bool(run["hardware_matches"]) and all(
                run["hardware_matches"].values()
            )
        if name == "extra":
            run["registers"] = dict(
                re.findall(r"([A-Z][A-Z0-9_]*)=0x([0-9a-fA-F]{8})", text)
            )
            run["hardware_matches"] = {
                key: run["registers"].get(key) == hardware_extra[key].lower()
                for key in ["ID_MMFR3", "ID_ISAR5", "FPSID", "MVFR0", "MVFR1"]
            }
            success &= all(run["hardware_matches"].values())
        if name in ["instructions", "vfp", "atomic"]:
            summary = re.search(
                r"TOTAL=0x([0-9a-f]+) FAILED=0x([0-9a-f]+) CHECKSUM=0x([0-9a-f]+)", text
            )
            run["summary"] = [int(x, 16) for x in summary.groups()] if summary else None
            expected = {
                "instructions": [384, 0, 0xA8492CB6],
                "vfp": [64, 0, 0x601F7945],
                "atomic": [64, 0, 0xA81E78F7],
            }
            success &= run["summary"] == expected[name]
        if name == "mailbox" and machine in ["raspi1bplus", "raspi1b"]:
            success &= (
                "BOARD_REVISION response=80000000 length=80000004 value0=00900032"
                in text
            )
            success &= (
                "ARM_MEMORY response=80000000 length=80000008 value0=00000000 value1=1f000000"
                in text
            )
            success &= (
                "VC_MEMORY response=80000000 length=80000008 value0=1f000000 value1=01000000"
                in text
            )
        if name == "mailbox" and machine in ["raspi1ap", "raspi0"]:
            success &= (
                "VC_MEMORY response=80000000 length=80000008 value0=1c000000 value1=04000000"
                in text
            )
        run["passed"] = bool(success)
        report["runs"].append(run)
        failed |= not success
        print(machine, name, "PASS" if success else "FAIL", flush=True)
report["all_passed"] = not failed
(out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
raise SystemExit(int(failed))
