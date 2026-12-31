# Focused local Raspberry Pi build. Use with --without-default-devices.
CONFIG_RASPI=y
# QEMU 11.1.2 compiles the GICv5 CPU interface even in this focused build.
# Link its backing implementation; no GICv5 device is attached to the Pi.
CONFIG_ARM_GICV5=y
