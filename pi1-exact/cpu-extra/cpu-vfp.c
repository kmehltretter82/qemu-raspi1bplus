/* Normal finite VFPv2 arithmetic: exact binary operands/results only. */
typedef unsigned int u32;
typedef unsigned long long u64;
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
static void hex64(u64 n)
{
    hex32((u32)(n >> 32));
    hex32((u32)n);
}
struct c32 {
    u32 a, b, expected;
};
struct c64 {
    u64 a, b, expected;
};
static u32 op32_ADD(u32 a, u32 b)
{
    union {
        u32 u;
        float f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vadd.f32 %0,%1,%2" : "=t"(r.f) : "t"(x.f), "t"(y.f));
    return r.u;
}
static u64 op64_ADD(u64 a, u64 b)
{
    union {
        u64 u;
        double f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vadd.f64 %P0,%P1,%P2" : "=w"(r.f) : "w"(x.f), "w"(y.f));
    return r.u;
}
static const struct c32 cases32_ADD[] = {
    {0x3f800000u, 0x40000000u, 0x40400000u},
    {0x40000000u, 0x40800000u, 0x40c00000u},
    {0xbf800000u, 0x40000000u, 0x3f800000u},
    {0x3f000000u, 0x3e800000u, 0x3f400000u},
    {0x41000000u, 0x40000000u, 0x41200000u},
    {0x41800000u, 0x40800000u, 0x41a00000u},
    {0x00000000u, 0x3f800000u, 0x3f800000u},
    {0x44800000u, 0x40000000u, 0x44804000u},
};
static const struct c64 cases64_ADD[] = {
    {0x3ff0000000000000ull, 0x4000000000000000ull, 0x4008000000000000ull},
    {0x4000000000000000ull, 0x4010000000000000ull, 0x4018000000000000ull},
    {0xbff0000000000000ull, 0x4000000000000000ull, 0x3ff0000000000000ull},
    {0x3fe0000000000000ull, 0x3fd0000000000000ull, 0x3fe8000000000000ull},
    {0x4020000000000000ull, 0x4000000000000000ull, 0x4024000000000000ull},
    {0x4030000000000000ull, 0x4010000000000000ull, 0x4034000000000000ull},
    {0x0000000000000000ull, 0x3ff0000000000000ull, 0x3ff0000000000000ull},
    {0x4090000000000000ull, 0x4000000000000000ull, 0x4090080000000000ull},
};
static u32 op32_SUB(u32 a, u32 b)
{
    union {
        u32 u;
        float f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vsub.f32 %0,%1,%2" : "=t"(r.f) : "t"(x.f), "t"(y.f));
    return r.u;
}
static u64 op64_SUB(u64 a, u64 b)
{
    union {
        u64 u;
        double f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vsub.f64 %P0,%P1,%P2" : "=w"(r.f) : "w"(x.f), "w"(y.f));
    return r.u;
}
static const struct c32 cases32_SUB[] = {
    {0x3f800000u, 0x40000000u, 0xbf800000u},
    {0x40000000u, 0x40800000u, 0xc0000000u},
    {0xbf800000u, 0x40000000u, 0xc0400000u},
    {0x3f000000u, 0x3e800000u, 0x3e800000u},
    {0x41000000u, 0x40000000u, 0x40c00000u},
    {0x41800000u, 0x40800000u, 0x41400000u},
    {0x00000000u, 0x3f800000u, 0xbf800000u},
    {0x44800000u, 0x40000000u, 0x447f8000u},
};
static const struct c64 cases64_SUB[] = {
    {0x3ff0000000000000ull, 0x4000000000000000ull, 0xbff0000000000000ull},
    {0x4000000000000000ull, 0x4010000000000000ull, 0xc000000000000000ull},
    {0xbff0000000000000ull, 0x4000000000000000ull, 0xc008000000000000ull},
    {0x3fe0000000000000ull, 0x3fd0000000000000ull, 0x3fd0000000000000ull},
    {0x4020000000000000ull, 0x4000000000000000ull, 0x4018000000000000ull},
    {0x4030000000000000ull, 0x4010000000000000ull, 0x4028000000000000ull},
    {0x0000000000000000ull, 0x3ff0000000000000ull, 0xbff0000000000000ull},
    {0x4090000000000000ull, 0x4000000000000000ull, 0x408ff00000000000ull},
};
static u32 op32_MUL(u32 a, u32 b)
{
    union {
        u32 u;
        float f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vmul.f32 %0,%1,%2" : "=t"(r.f) : "t"(x.f), "t"(y.f));
    return r.u;
}
static u64 op64_MUL(u64 a, u64 b)
{
    union {
        u64 u;
        double f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vmul.f64 %P0,%P1,%P2" : "=w"(r.f) : "w"(x.f), "w"(y.f));
    return r.u;
}
static const struct c32 cases32_MUL[] = {
    {0x3f800000u, 0x40000000u, 0x40000000u},
    {0x40000000u, 0x40800000u, 0x41000000u},
    {0xbf800000u, 0x40000000u, 0xc0000000u},
    {0x3f000000u, 0x3e800000u, 0x3e000000u},
    {0x41000000u, 0x40000000u, 0x41800000u},
    {0x41800000u, 0x40800000u, 0x42800000u},
    {0x00000000u, 0x3f800000u, 0x00000000u},
    {0x44800000u, 0x40000000u, 0x45000000u},
};
static const struct c64 cases64_MUL[] = {
    {0x3ff0000000000000ull, 0x4000000000000000ull, 0x4000000000000000ull},
    {0x4000000000000000ull, 0x4010000000000000ull, 0x4020000000000000ull},
    {0xbff0000000000000ull, 0x4000000000000000ull, 0xc000000000000000ull},
    {0x3fe0000000000000ull, 0x3fd0000000000000ull, 0x3fc0000000000000ull},
    {0x4020000000000000ull, 0x4000000000000000ull, 0x4030000000000000ull},
    {0x4030000000000000ull, 0x4010000000000000ull, 0x4050000000000000ull},
    {0x0000000000000000ull, 0x3ff0000000000000ull, 0x0000000000000000ull},
    {0x4090000000000000ull, 0x4000000000000000ull, 0x40a0000000000000ull},
};
static u32 op32_DIV(u32 a, u32 b)
{
    union {
        u32 u;
        float f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vdiv.f32 %0,%1,%2" : "=t"(r.f) : "t"(x.f), "t"(y.f));
    return r.u;
}
static u64 op64_DIV(u64 a, u64 b)
{
    union {
        u64 u;
        double f;
    } x = {.u = a}, y = {.u = b}, r;
    asm volatile("vdiv.f64 %P0,%P1,%P2" : "=w"(r.f) : "w"(x.f), "w"(y.f));
    return r.u;
}
static const struct c32 cases32_DIV[] = {
    {0x3f800000u, 0x40000000u, 0x3f000000u},
    {0x40000000u, 0x40800000u, 0x3f000000u},
    {0xbf800000u, 0x40000000u, 0xbf000000u},
    {0x3f000000u, 0x3e800000u, 0x40000000u},
    {0x41000000u, 0x40000000u, 0x40800000u},
    {0x41800000u, 0x40800000u, 0x40800000u},
    {0x00000000u, 0x3f800000u, 0x00000000u},
    {0x44800000u, 0x40000000u, 0x44000000u},
};
static const struct c64 cases64_DIV[] = {
    {0x3ff0000000000000ull, 0x4000000000000000ull, 0x3fe0000000000000ull},
    {0x4000000000000000ull, 0x4010000000000000ull, 0x3fe0000000000000ull},
    {0xbff0000000000000ull, 0x4000000000000000ull, 0xbfe0000000000000ull},
    {0x3fe0000000000000ull, 0x3fd0000000000000ull, 0x4000000000000000ull},
    {0x4020000000000000ull, 0x4000000000000000ull, 0x4010000000000000ull},
    {0x4030000000000000ull, 0x4010000000000000ull, 0x4010000000000000ull},
    {0x0000000000000000ull, 0x3ff0000000000000ull, 0x0000000000000000ull},
    {0x4090000000000000ull, 0x4000000000000000ull, 0x4080000000000000ull},
};
static u32 total, failed, checksum = 0x811c9dc5u;
static void run32(const char *name, const struct c32 *c, u32 count,
                  u32 (*op)(u32, u32))
{
    u32 i, bad = 0;
    for (i = 0; i < count; i++) {
        u32 a = op(c[i].a, c[i].b);
        total++;
        checksum = (checksum ^ a) * 0x01000193u;
        if (a != c[i].expected) {
            bad++;
            failed++;
            out("VFP_CASE_FAIL ");
            out(name);
            out(" got=");
            hex32(a);
            out(" expected=");
            hex32(c[i].expected);
            out("\n");
        }
    }
    out("VFP32 ");
    out(name);
    out(" failed=0x");
    hex32(bad);
    out("\n");
}
static void run64(const char *name, const struct c64 *c, u32 count,
                  u64 (*op)(u64, u64))
{
    u32 i, bad = 0;
    for (i = 0; i < count; i++) {
        u64 a = op(c[i].a, c[i].b);
        total++;
        checksum = (checksum ^ (u32)a) * 0x01000193u;
        checksum = (checksum ^ (u32)(a >> 32)) * 0x01000193u;
        if (a != c[i].expected) {
            bad++;
            failed++;
            out("VFP_CASE_FAIL ");
            out(name);
            out(" got=");
            hex64(a);
            out(" expected=");
            hex64(c[i].expected);
            out("\n");
        }
    }
    out("VFP64 ");
    out(name);
    out(" failed=0x");
    hex32(bad);
    out("\n");
}
int main(void)
{
    run32("ADD", cases32_ADD, 8, op32_ADD);
    run64("ADD", cases64_ADD, 8, op64_ADD);
    run32("SUB", cases32_SUB, 8, op32_SUB);
    run64("SUB", cases64_SUB, 8, op64_SUB);
    run32("MUL", cases32_MUL, 8, op32_MUL);
    run64("MUL", cases64_MUL, 8, op64_MUL);
    run32("DIV", cases32_DIV, 8, op32_DIV);
    run64("DIV", cases64_DIV, 8, op64_DIV);
    out("VFP_TOTAL=0x");
    hex32(total);
    out(" FAILED=0x");
    hex32(failed);
    out(" CHECKSUM=0x");
    hex32(checksum);
    out("\nVFP_COMPLETE\n");
    return failed ? 1 : 0;
}
