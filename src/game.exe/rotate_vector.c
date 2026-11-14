#include "geometry.h"

/* T1 EFFECT.C, verified against JP GAME.EXE 80060268. */
void RotateVectorS(SVECTOR *vector, int rx, int ry, int rz)
{
    MATRIX matrix;
    SVECTOR rotation = {
        .vx = (short)rx,
        .vy = (short)ry,
        .vz = (short)rz
    };
    SVECTOR output;

    RotMatrixYXZ(&rotation, &matrix);
    ApplyMatrixSV(&matrix, vector, &output);
    vector->vx = output.vx;
    vector->vy = output.vy;
    vector->vz = output.vz;
}
