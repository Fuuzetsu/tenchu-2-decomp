#ifndef TENCHU2_SCALAR_NORMALIZE_MATH_H
#define TENCHU2_SCALAR_NORMALIZE_MATH_H

#include "sdk_normalize.h"

/* Scalar meaning of the GTE leading-sign-bit counter, including 0 and -1. */
static inline int LeadingSignBits(long value)
{
    unsigned long bits = value < 0 ? ~value : value;
    int count = 32;

    while (bits) {
        bits >>= 1;
        count--;
    }
    return count;
}

static inline long RootTableIndex(long value, int even_leading)
{
    long normalized;

    if (even_leading >= 24)
        normalized = (unsigned long)value << (even_leading - 24);
    else
        normalized = value >> (24 - even_leading);
    return normalized - 64;
}

#endif
