#include "sdk_view.h"

void gte_rotate_z_matrix(MATRIX *matrix, int angle)
{
    MATRIX rotation;
    int cosine = rcos(angle / 360);
    int sine = rsin(angle / 360);

    /* Trig is evaluated even for zero. Keep the original uninitialized pad. */
    if (angle != 0) {
        rotation.m[0][0] = cosine;
        rotation.m[0][1] = -sine;
        rotation.m[0][2] = 0;
        rotation.m[1][0] = sine;
        rotation.m[1][1] = cosine;
        rotation.m[1][2] = 0;
        rotation.m[2][0] = 0;
        rotation.m[2][1] = 0;
        rotation.m[2][2] = 4096;
        rotation.t[0] = 0;
        rotation.t[1] = 0;
        rotation.t[2] = 0;
        MulMatrix(matrix, &rotation);
    }
}
