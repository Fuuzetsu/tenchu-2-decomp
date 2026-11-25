#include "sdk_trig.h"

/* Each fixed-point product wraps before shifting. Intermediate products remain
 * full words: narrowing sysx/cysx early changes extreme table inputs. */
#define PRODUCT(a, b) ((int)((unsigned int)(a) * (unsigned int)(b)) >> 12)

MATRIX *RotMatrixYXZ(SVECTOR *rotation, MATRIX *matrix)
{
    int angle = rotation->vx;
    unsigned int pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    int sx = (short)pair, cx = (int)pair >> 16;
    int sy, cy, sz, cz, sysx, cysx;

    if (angle < 0)
        sx = -sx;
    angle = rotation->vy;
    pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    sy = (short)pair;
    cy = (int)pair >> 16;
    if (angle < 0)
        sy = -sy;

    /* Cache Z before any output store, but sample its table pair afterwards.
     * Both the angle record and the writable trig table can overlap output. */
    angle = rotation->vz;
    matrix->m[1][2] = -sx;
    matrix->m[0][2] = PRODUCT(sy, cx);
    matrix->m[2][2] = PRODUCT(cy, cx);
    pair = SdkRotationTrig[(angle < 0 ? -angle : angle) & 4095];
    sz = (short)pair;
    cz = (int)pair >> 16;
    if (angle < 0)
        sz = -sz;

    matrix->m[1][0] = PRODUCT(sz, cx);
    matrix->m[1][1] = PRODUCT(cz, cx);
    sysx = PRODUCT(sy, sx);
    matrix->m[0][0] = PRODUCT(cy, cz) + PRODUCT(sysx, sz);
    matrix->m[0][1] = -PRODUCT(cy, sz) + PRODUCT(sysx, cz);
    cysx = PRODUCT(cy, sx);
    matrix->m[2][1] = PRODUCT(sy, sz) + PRODUCT(cysx, cz);
    matrix->m[2][0] = -PRODUCT(sy, cz) + PRODUCT(cysx, sz);
    return matrix;
}

#undef PRODUCT
