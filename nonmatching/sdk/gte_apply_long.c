#include "gte_matrix_math.h"

static inline void SplitComponent(long value, short *high, short *low)
{
    unsigned long magnitude = value < 0 ? 0u - value : value;
    long upper = magnitude >> 15;
    long lower = magnitude & 32767;

    /* The IR transfers narrow both parts. INT_MIN's high part becomes zero. */
    *high = value < 0 ? -upper : upper;
    *low = value < 0 ? -lower : lower;
}

VECTOR *ApplyMatrixLV(MATRIX *matrix, VECTOR *input, VECTOR *output)
{
    volatile VECTOR *destination = output;
    short high_x, high_y, high_z, low_x, low_y, low_z;
    unsigned long result[3];
    int row;

    SplitComponent(input->vx, &high_x, &low_x);
    SplitComponent(input->vy, &high_y, &low_y);
    SplitComponent(input->vz, &high_z, &low_z);
    for (row = 0; row < 3; row++) {
        unsigned long high = MatrixDot(matrix->m[row], high_x, high_y, high_z);
        unsigned long low = MatrixDot(matrix->m[row], low_x, low_y, low_z) >> 12;
        result[row] = (high << 3) + low;
    }
    destination->vx = result[0];
    destination->vy = result[1];
    destination->vz = result[2];
    return output;
}
