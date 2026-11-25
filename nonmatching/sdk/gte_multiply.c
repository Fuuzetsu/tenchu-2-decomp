#include "gte_matrix_product.h"

MATRIX *MulMatrix(MATRIX *left, MATRIX *right)
{
    return MatrixProduct(left, right, left);
}
