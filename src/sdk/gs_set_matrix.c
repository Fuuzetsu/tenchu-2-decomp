#include "model.h"

void GsSetLsMatrix(MATRIX *matrix)
{
    SetRotMatrix(matrix);
    SetTransMatrix(matrix);
}
