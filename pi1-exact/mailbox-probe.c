/* Read-only firmware-property requests in a private bare-metal QEMU guest. */
typedef unsigned int u32;
static volatile u32 buffer[8] __attribute__((aligned(16)));
static void out(const char *s)
{
    volatile u32 *uart = (volatile u32 *)0x20201000;
    while (*s) {
        while (uart[6] & 0x20) {
        }
        *uart = (unsigned char)*s++;
    }
}
static void hex(u32 n)
{
    char text[9];
    int i;
    for (i = 0; i < 8; ++i)
        text[i] = "0123456789abcdef"[(n >> (28 - i * 4)) & 15];
    text[8] = 0;
    out(text);
}
static void request(const char *name, u32 tag)
{
    volatile u32 *mbox = (volatile u32 *)0x2000b880;
    u32 address = (u32)buffer | 8;
    u32 count = 0;
    buffer[0] = sizeof(buffer);
    buffer[1] = 0;
    buffer[2] = tag;
    buffer[3] = 8;
    buffer[4] = 0;
    buffer[5] = 0;
    buffer[6] = 0;
    buffer[7] = 0;
    asm volatile("mcr p15, 0, %0, c7, c10, 4" : : "r"(0) : "memory");
    while (mbox[6] & 0x80000000)
        if (++count > 1000000)
            goto timeout;
    mbox[8] = address;
    for (;;) {
        if (++count > 1000000)
            goto timeout;
        if (!(mbox[6] & 0x40000000) && mbox[0] == address)
            break;
    }
    out(name);
    out(" response=");
    hex(buffer[1]);
    out(" length=");
    hex(buffer[4]);
    out(" value0=");
    hex(buffer[5]);
    out(" value1=");
    hex(buffer[6]);
    out("\r\n");
    return;
timeout:
    out(name);
    out(" TIMEOUT\r\n");
}
int main(void)
{
    request("BOARD_MODEL", 0x00010001);
    request("BOARD_REVISION", 0x00010002);
    request("ARM_MEMORY", 0x00010005);
    request("VC_MEMORY", 0x00010006);
    request("DMA_CHANNELS", 0x00060001);
    out("MAILBOX_PROBE_COMPLETE\r\n");
    return 0;
}
