#ifndef TENCHU2_SCALAR_MATRIX_PRODUCT_H
#define TENCHU2_SCALAR_MATRIX_PRODUCT_H

#include "gte_matrix_math.h"

static inline MATRIX *MatrixProduct(MATRIX *left, MATRIX *right, MATRIX *output)
{
    short result[3][3];
    volatile unsigned long *words = (volatile unsigned long *)output;
    int row, column;

    /* Compute every coefficient before writing an overlapping destination. */
    for (column = 0; column < 3; column++) {
        short x = right->m[0][column];
        short y = right->m[1][column];
        short z = right->m[2][column];
        for (row = 0; row < 3; row++)
            result[row][column] = MatrixSaturate(
                MatrixDot(left->m[row], x, y, z) >> 12);
    }

    /* Packed stores reproduce the observable order and sign-filled padding. */
    words[0] = (unsigned short)result[0][0] |
               (unsigned long)(unsigned short)result[0][1] << 16;
    words[3] = (unsigned short)result[2][0] |
               (unsigned long)(unsigned short)result[2][1] << 16;
    words[1] = (unsigned short)result[0][2] |
               (unsigned long)(unsigned short)result[1][0] << 16;
    words[2] = (unsigned short)result[1][1] |
               (unsigned long)(unsigned short)result[1][2] << 16;
    words[4] = (long)result[2][2];
    return output;
}

#endif
