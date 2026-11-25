#include "gte_matrix_math.h"

VECTOR *ApplyMatrix(MATRIX *matrix, SVECTOR *input, VECTOR *output)
{
    volatile VECTOR *destination = output;
    short x = input->vx, y = input->vy, z = input->vz;
    long result_x = MatrixDot(matrix->m[0], x, y, z) >> 12;
    long result_y = MatrixDot(matrix->m[1], x, y, z) >> 12;
    long result_z = MatrixDot(matrix->m[2], x, y, z) >> 12;

    destination->vx = result_x;
    destination->vy = result_y;
    destination->vz = result_z;
    return output;
}
