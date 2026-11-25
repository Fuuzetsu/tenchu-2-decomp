#include "sdk_trig.h"

#define PRODUCT(a, b) ((int)((unsigned int)(a) * (unsigned int)(b)) >> 12)

MATRIX *RotMatrixZYX(SVECTOR *rotation, MATRIX *matrix)
{
    int angle = rotation->vx;
    unsigned int pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    int sx = (short)pair, cx = (int)pair >> 16;
    int sy, cy, sz, cz, sxsy, sycx;

    if (angle < 0)
        sx = -sx;
    angle = rotation->vy;
    pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    sy = (short)pair;
    cy = (int)pair >> 16;
    if (angle < 0)
        sy = -sy;

    /* Match the live table lookup after the first three coefficient stores. */
    angle = rotation->vz;
    matrix->m[2][0] = -sy;
    matrix->m[2][1] = PRODUCT(sx, cy);
    matrix->m[2][2] = PRODUCT(cx, cy);
    pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    sz = (short)pair;
    cz = (int)pair >> 16;
    if (angle < 0)
        sz = -sz;

    matrix->m[0][0] = PRODUCT(cy, cz);
    matrix->m[1][0] = PRODUCT(sz, cy);
    sxsy = PRODUCT(sx, sy);
    matrix->m[0][1] = PRODUCT(sxsy, cz) - PRODUCT(sz, cx);
    matrix->m[1][1] = PRODUCT(sxsy, sz) + PRODUCT(cx, cz);
    sycx = PRODUCT(sy, cx);
    matrix->m[0][2] = PRODUCT(sycx, cz) + PRODUCT(sx, sz);
    matrix->m[1][2] = PRODUCT(sycx, sz) - PRODUCT(sx, cz);
    return matrix;
}

#undef PRODUCT
