/* Defined ARMv6 condition flags and ordinary aligned exclusive word updates.
 * Only private process/guest memory, bounded retries; no privileged register
 * writes, device accesses or fault-generating instructions.
 */
typedef unsigned int u32;
#ifndef BARE_METAL
#include <stdio.h>
static void out(const char *s)
{
    fputs(s, stdout);
}
#else
static void out(const char *s)
{
    while (*s) {
        volatile u32 *u = (volatile u32 *)0x20201000;
        while (u[6] & 0x20) {
        }
        *u = (unsigned char)*s++;
    }
}
#endif
static void hex32(u32 n)
{
    char b[9];
    int i;
    for (i = 0; i < 8; i++)
        b[i] = "0123456789abcdef"[(n >> (28 - 4 * i)) & 15];
    b[8] = 0;
    out(b);
}
struct testcase {
    u32 a, b, expected;
};
static const struct testcase flags_cases[] = {
    {0x00000000u, 0x7fffffffu, 0x00000000u},
    {0x00000001u, 0x6485c155u, 0x00000000u},
    {0xffffffffu, 0x03312c90u, 0x20000000u},
    {0x7fffffffu, 0xdfd5606du, 0x20000000u},
    {0x80000000u, 0xa56791e7u, 0x30000000u},
    {0x12345678u, 0xdd14237eu, 0x80000000u},
    {0x89abcdefu, 0x00000001u, 0x80000000u},
    {0x00ff00ffu, 0x89abcdefu, 0x80000000u},
    {0x6485c155u, 0xb41c8397u, 0x20000000u},
    {0x46f8cf25u, 0xac83adbau, 0x80000000u},
    {0x8ca79577u, 0xa62814e3u, 0x30000000u},
    {0xb41c8397u, 0x219d0699u, 0x80000000u},
    {0x7ee36cf5u, 0x0e2ff84au, 0x90000000u},
    {0x03312c90u, 0x80000000u, 0x80000000u},
    {0xe65bcd32u, 0x46f8cf25u, 0x20000000u},
    {0x3ee1dda5u, 0xe65bcd32u, 0x20000000u},
    {0xac83adbau, 0x6bf1f7b8u, 0x20000000u},
    {0x6dacf6a0u, 0x365f1976u, 0x90000000u},
    {0xdfd5606du, 0xd233e846u, 0xa0000000u},
    {0x6bf1f7b8u, 0xffffffffu, 0x20000000u},
    {0x2d1c83e6u, 0x00ff00ffu, 0x00000000u},
    {0xa62814e3u, 0x7ee36cf5u, 0x20000000u},
    {0xdedcd9e4u, 0x6dacf6a0u, 0x20000000u},
    {0xa56791e7u, 0xdedcd9e4u, 0xa0000000u},
    {0x365f1976u, 0x7763e55bu, 0x90000000u},
    {0x0f679b01u, 0x00000000u, 0x00000000u},
    {0x219d0699u, 0x12345678u, 0x00000000u},
    {0x7763e55bu, 0x8ca79577u, 0x20000000u},
    {0xdd14237eu, 0x3ee1dda5u, 0x20000000u},
    {0xd233e846u, 0x2d1c83e6u, 0x80000000u},
    {0x077e3857u, 0x0f679b01u, 0x00000000u},
    {0x0e2ff84au, 0x077e3857u, 0x00000000u},
};
static const u32 atomic_cases[] = {
    0x00000000u, 0x00000001u, 0xffffffffu, 0x7fffffffu, 0x80000000u,
    0x12345678u, 0x89abcdefu, 0x00ff00ffu, 0x6485c155u, 0x46f8cf25u,
    0x8ca79577u, 0xb41c8397u, 0x7ee36cf5u, 0x03312c90u, 0xe65bcd32u,
    0x3ee1dda5u, 0xac83adbau, 0x6dacf6a0u, 0xdfd5606du, 0x6bf1f7b8u,
    0x2d1c83e6u, 0xa62814e3u, 0xdedcd9e4u, 0xa56791e7u, 0x365f1976u,
    0x0f679b01u, 0x219d0699u, 0x7763e55bu, 0xdd14237eu, 0xd233e846u,
    0x077e3857u, 0x0e2ff84au};
static u32 total, failed, checksum = 0x811c9dc5u, max_attempts;
int main(void)
{
    u32 i;
    for (i = 0; i < 32; i++) {
        u32 sum, apsr;
        asm volatile("adds %0,%2,%3\n mrs %1,cpsr"
                     : "=&r"(sum), "=&r"(apsr)
                     : "r"(flags_cases[i].a), "r"(flags_cases[i].b)
                     : "cc");
        apsr &= 0xf0000000u;
        total++;
        checksum = (checksum ^ apsr) * 0x01000193u;
        if (apsr != flags_cases[i].expected) {
            failed++;
            out("FLAGS_FAIL index=");
            hex32(i);
            out(" got=");
            hex32(apsr);
            out("\n");
        }
    }
    for (i = 0; i < 32; i++) {
        volatile u32 word __attribute__((aligned(4))) = atomic_cases[i];
        u32 count = 0, status = 1, value = 0;
        do {
            asm volatile("ldrex %0,[%3]\n add %0,%0,#1\n strex %1,%0,[%3]"
                         : "=&r"(value), "=&r"(status), "+m"(word)
                         : "r"(&word)
                         : "cc", "memory");
            count++;
        } while (status && count < 4096);
        if (count > max_attempts)
            max_attempts = count;
        total++;
        checksum = (checksum ^ word) * 0x01000193u;
        if (status || word != atomic_cases[i] + 1u) {
            failed++;
            out("EXCLUSIVE_FAIL index=");
            hex32(i);
            out(" got=");
            hex32(word);
            out("\n");
        }
    }
    out("FLAGS_ATOMIC_TOTAL=0x");
    hex32(total);
    out(" FAILED=0x");
    hex32(failed);
    out(" CHECKSUM=0x");
    hex32(checksum);
    out(" MAX_EXCLUSIVE_ATTEMPTS=0x");
    hex32(max_attempts);
    out("\nFLAGS_ATOMIC_COMPLETE\n");
    return failed ? 1 : 0;
}
