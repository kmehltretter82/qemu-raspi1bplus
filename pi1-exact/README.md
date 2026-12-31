# Comparing the emulator with a Pi 1 B+

The reference board was a 512 MiB Model B+ revision 1.2 with an ARM1176JZF-S.
The measurements below were collected on October 10, 2026. The test runner
uses the saved values and runs entirely on the host.

## CPU probes

[hardware.json](hardware.json) contains 15 stable CPU identification values
and five additional feature and VFP values. The test excludes boot-dependent
control registers and records the known TLB and debug differences separately.
The guest reads registers using the assembly probes in `cpu-registers/`
and `cpu-extra/` and prints results over the emulated PL011 UART.

The same C computations ran natively on the physical Pi. Each guest suite
must finish with the expected number of cases, zero failures and the
reference checksum.

| Suite | Cases | Hardware checksum |
| --- | ---: | --- |
| ARMv6 arithmetic, byte order and DSP | 384 | `a8492cb6` |
| VFPv2 single and double precision | 64 | `601f7945` |
| Condition flags and exclusive word accesses | 64 | `a81e78f7` |

The floating-point cases use finite operands with exact results. Exclusive
accesses run on one CPU without contention. These tests leave exceptional
floating-point behavior, concurrency and physical timing open.

## Interrupts and timers

The three enable and disable register pairs returned identical masks
in 64 samples per bank. The observed masks were `0x00140c08`, `0x03266503`
and `0x06`. A controlled UART transmit interrupt produced pending register 2
value `0x02000000` and basic pending value `0x00080000`.

The UART observation directly covers source 57. The test applies the
documented duplication rule to the other sources using sections 7.5 and 12
of the [BCM2835 ARM Peripherals manual](https://datasheets.raspberrypi.com/bcm2835/bcm2835-peripherals.pdf).
The reset check arms a comparison, resets QEMU and verifies that the old
deadline no longer raises an interrupt.

## Migration

The runner creates a source and destination with equal qtest virtual clocks.
It checks each compare channel before and after the interrupt latches.
One set starts at 100 microseconds. The other starts five microseconds
before the 32-bit low counter wraps, placing a ten-microsecond deadline
across rollover. A separate scenario verifies concurrent IRQ and FIQ outputs.
These checks exercise QEMU state transfer between matching builds.

## Run one suite

From the repository root, run any of the following after building QEMU.
Only the CPU and mailbox suite needs the compiled guest probes.

```sh
sh pi1-exact/build-probes.sh
python3 pi1-exact/verify.py
python3 pi1-exact/verify-peripherals.py
python3 pi1-exact/verify-migration.py --scenario armed --channel 3 --start-us 4294967291
```

## Linux boot observation

An earlier smoke test reached `bcm2835_power_probe` and stopped with an
external abort. The physical board exposes an ASB bridge at `0x2000a000`
with ID `0x62726467` at offset `0x20`. The current model lacks that mapping.
The regression suite does not boot Linux or test bridge power transitions.
