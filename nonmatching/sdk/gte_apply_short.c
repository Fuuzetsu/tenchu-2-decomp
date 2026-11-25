#include "gte_matrix_math.h"

SVECTOR *ApplyMatrixSV(MATRIX *matrix, SVECTOR *input, SVECTOR *output)
{
    volatile SVECTOR *destination = output;
    short x = input->vx, y = input->vy, z = input->vz;
    short result_x = MatrixSaturate(MatrixDot(matrix->m[0], x, y, z) >> 12);
    short result_y = MatrixSaturate(MatrixDot(matrix->m[1], x, y, z) >> 12);
    short result_z = MatrixSaturate(MatrixDot(matrix->m[2], x, y, z) >> 12);

    /* Preserve the SDK's three separately observable output stores. */
    destination->vx = result_x;
    destination->vy = result_y;
    destination->vz = result_z;
    return output;
}
