#include "gte_matrix_product.h"

MATRIX *MulMatrix2(MATRIX *left, MATRIX *right)
{
    return MatrixProduct(left, right, right);
}
