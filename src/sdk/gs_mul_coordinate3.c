#include "model.h"

void GsMulCoord3(MATRIX *parent, MATRIX *local)
{
    VECTOR translation;

    ApplyMatrixLV(parent, (VECTOR *)local->t, &translation);
    MulMatrix(parent, local);
    parent->t[0] = (unsigned long)translation.vx + parent->t[0];
    parent->t[1] = (unsigned long)translation.vy + parent->t[1];
    parent->t[2] = (unsigned long)translation.vz + parent->t[2];
}
