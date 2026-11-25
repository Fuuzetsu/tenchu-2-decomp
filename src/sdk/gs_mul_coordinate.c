#include "model.h"

void GsMulCoord2(MATRIX *parent, MATRIX *local)
{
    VECTOR translation;

    ApplyMatrixLV(parent, (VECTOR *)local->t, &translation);
    MulMatrix2(parent, local);
    local->t[0] = (unsigned long)translation.vx + parent->t[0];
    local->t[1] = (unsigned long)translation.vy + parent->t[1];
    local->t[2] = (unsigned long)translation.vz + parent->t[2];
}
