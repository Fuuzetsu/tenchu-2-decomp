#include "sdk_background.h"

int gte_scale_matrix(MATRIX *matrix, short x, short y, short z)
{
    int changed = 0;

    /* Scale columns. All three products precede the stores in each column;
     * unity skips that column, including its reads and halfword writes. */
    if (x != 4096) {
        int a, b, c;
        a = matrix->m[0][0] * x;
        b = matrix->m[1][0] * x;
        c = matrix->m[2][0] * x;
        changed = 1;
        matrix->m[0][0] = a >> 12;
        matrix->m[1][0] = b >> 12;
        matrix->m[2][0] = c >> 12;
    }
    if (y != 4096) {
        int a, b, c;
        a = matrix->m[0][1] * y;
        b = matrix->m[1][1] * y;
        c = matrix->m[2][1] * y;
        changed = 1;
        matrix->m[0][1] = a >> 12;
        matrix->m[1][1] = b >> 12;
        matrix->m[2][1] = c >> 12;
    }
    if (z != 4096) {
        int a, b, c;
        a = matrix->m[0][2] * z;
        b = matrix->m[1][2] * z;
        c = matrix->m[2][2] * z;
        changed = 1;
        matrix->m[0][2] = a >> 12;
        matrix->m[1][2] = b >> 12;
        matrix->m[2][2] = c >> 12;
    }
    return changed;
}
