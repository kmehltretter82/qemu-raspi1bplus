#!/bin/sh
# Build the six bare-metal images used by verify.py.
set -eu
cd "$(dirname "$0")"
cc=${ARM_CC:-arm-none-eabi-gcc}
compile() {
    "$cc" -mcpu=arm1176jzf-s -marm -mfpu=vfp -mfloat-abi=softfp \
        -DBARE_METAL -ffreestanding -fno-builtin -nostdlib -O2 \
        -Wl,--build-id=none "$@"
}
compile -T cpu-registers/probe.ld cpu-registers/probe.S -o cpu-registers/probe.elf
compile -T cpu-extra/probe.ld cpu-extra/probe-extra.S -o cpu-extra/probe-extra.elf
for test in cpu-instructions cpu-atomic-flags cpu-vfp mailbox-probe; do
    start=cpu-extra/instructions-start.S
    image=cpu-extra/$test
    case "$test" in
        cpu-vfp) start=cpu-extra/vfp-start.S ;;
        mailbox-probe) image=$test ;;
    esac
    compile -T cpu-extra/instructions.ld "$start" "$image.c" -o "$image.elf"
done
