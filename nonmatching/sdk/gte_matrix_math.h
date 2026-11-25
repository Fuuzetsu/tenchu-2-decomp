#ifndef TENCHU2_SCALAR_MATRIX_MATH_H
#define TENCHU2_SCALAR_MATRIX_MATH_H

#include "geometry.h"

/* Arithmetic companions for the reviewed COP2 routines. They preserve buffer
 * results and aliases, but do not publish GTE registers, flags or timing.
 * Each product fits a signed word; their sum needs more than 32 bits. */
static inline long long MatrixDot(const short *row, short x, short y, short z)
{
    long long sum = (long)row[0] * x;
    sum += (long)row[1] * y;
    sum += (long)row[2] * z;
    return sum;
}

static inline short MatrixSaturate(long value)
{
    if (value > 32767)
        return 32767;
    if (value < -32768)
        return -32768;
    return value;
}

#endif
