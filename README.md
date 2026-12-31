# QEMU for Raspberry Pi 1 Model B+

An experimental fork of QEMU 11.1.2 for the **Raspberry Pi 1 Model B+,
revision 1.2**. The `raspi1bplus` machine uses measurements from a physical
BCM2835 board. It runs bare-metal ARM1176 probes and supports repeatable
tests of interrupt delivery, timer deadlines and migration.

**Linux boot is incomplete.** The tested Raspberry Pi OS kernel stops
while probing the BCM2835 power controller. For a first run, use the
included probes. They need no SD card image or Raspberry Pi firmware.

## What the model reproduces

| Feature | Measured on the board | Behavior in this fork |
| --- | --- | --- |
| Board revision | `0x900032` | Reported by the firmware mailbox |
| Memory split | 496 MiB ARM and 16 MiB VideoCore | Default for the 512 MiB B+ profile |
| ARM1176 cache type | `0x1d152152` | Same register value, with 16 KiB instruction and data caches reported |
| Interrupt mask reads | Enable and disable registers returned equal values in 64 samples per bank | Both aliases return the enabled mask |
| UART interrupt 57 | Basic pending bit 19 set and bit 9 clear | Duplicated sources are excluded from the bank summary |
| TLB type and debug ID | `0x800` and `0x15121007` | Both read as zero |
| Available DMA channels | Firmware mask `0x7ff5` | Mailbox mask remains `0x3c` |

`raspi1b` is an alias for this B+ profile. The original 26-pin Model B
is a different board. The LAN9514 USB hub and Ethernet device remain
unimplemented. Cache timing, coherence and DMA behavior need further
measurements.

## Build the focused ARM emulator

Use a C compiler, Python 3, Meson, Ninja, pkg-config, GLib, Pixman and
libfdt development files. The test runner also uses `arm-none-eabi-gcc`
for the bare-metal guests. Configure may download Python build dependencies.

From the repository root, run

```sh
mkdir -p build-pi1b
cd build-pi1b
../configure --target-list=arm-softmmu \
    --without-default-features --without-default-devices \
    --with-devices-arm=pi1b --enable-tcg --enable-fdt=system \
    --disable-debug-info --disable-docs --disable-tools
ninja -j4 qemu-system-arm
./qemu-system-arm -machine help | grep raspi
cd ..
```

On macOS with Homebrew's `dtc`, run the following before configuring
to make libfdt visible to the compiler and linker.

```sh
export DEVELOPER_DIR=/Library/Developer/CommandLineTools
export CPATH="$(brew --prefix dtc)/include${CPATH:+:$CPATH}"
export LIBRARY_PATH="$(brew --prefix dtc)/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
```

## Run the checks

```sh
python3 pi1-exact/check.py
```

The runner rebuilds six guest programs, launches QEMU locally and checks
the results. It needs permission to open local Unix sockets. Use
`--qemu /path/to/qemu-system-arm` to test another build. Logs and JSON
reports go to `pi1-exact/results/` and can contain local paths.

| Suite | Coverage | Verified on Apple Silicon |
| --- | --- | --- |
| CPU and mailbox | Six probes each on `raspi1bplus`, `raspi1b`, `raspi1ap` and `raspi0` | 24/24 runs |
| Peripherals | Interrupt masks, pending summaries, FIQ routing, timer compares and reset | 303/303 checks |
| Migration | Four timer channels, ordinary time and rollover, armed and latched states, IRQ and FIQ outputs | 174/174 checks |

Each machine runs 512 deterministic instruction cases. See the
[measurement notes](pi1-exact/README.md) for the hardware reference,
checksums and limits of the tests.

## Compatibility

The ARM1176 cache type change applies to the CPU model. Other machines
using the shared BCM2835 interrupt controller and timer also inherit those
device changes. The default VideoCore reservation for `raspi0` and
`raspi1ap` remains 64 MiB.

**Use matching builds for migration.** The system timer now saves four
compare timers and restores interrupt levels. It requires stream version 2.
Version 1 omitted the armed state and cannot be loaded by this fork.

## Source

The `upstream-release-11.1.2` tag marks a single imported
[QEMU 11.1.2 release snapshot](https://download.qemu.org/qemu-11.1.2.tar.xz).
The original release archive had SHA-256
`731b5681e4bb18be313231579b8efd0296c5b015fa36dc533874b639ba838016`.
The upstream commit history is available from the
[QEMU project](https://gitlab.com/qemu-project/qemu).

See the [upstream README](UPSTREAM.rst), [license overview](LICENSE)
and [COPYING](COPYING). This is an independent experimental fork.
