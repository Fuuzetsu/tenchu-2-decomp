#include "sdk_trig.h"

/* Scalar companion to the SDK's register-scheduled matrix routine. Each
 * multiply/add wraps to a word before the arithmetic fixed-point shift.
 * Row zero, matrix padding and translation are retained. */
MATRIX *RotMatrixX(long angle, MATRIX *matrix)
{
    unsigned int phase = angle < 0 ? 0u - angle : angle;
    unsigned int pair = SdkRotationTrig[phase & 4095];
    int sine = (short)pair;
    int cosine = (int)pair >> 16;
    int y0 = matrix->m[1][0], z0 = matrix->m[2][0];
    int y1 = matrix->m[1][1], z1 = matrix->m[2][1];
    int y2 = matrix->m[1][2], z2 = matrix->m[2][2];

    if (angle < 0)
        sine = -sine;
    matrix->m[1][0] = (int)((unsigned int)cosine * y0 - (unsigned int)sine * z0) >> 12;
    matrix->m[1][1] = (int)((unsigned int)cosine * y1 - (unsigned int)sine * z1) >> 12;
    matrix->m[1][2] = (int)((unsigned int)cosine * y2 - (unsigned int)sine * z2) >> 12;
    matrix->m[2][0] = (int)((unsigned int)sine * y0 + (unsigned int)cosine * z0) >> 12;
    matrix->m[2][1] = (int)((unsigned int)sine * y1 + (unsigned int)cosine * z1) >> 12;
    matrix->m[2][2] = (int)((unsigned int)sine * y2 + (unsigned int)cosine * z2) >> 12;
    return matrix;
}
