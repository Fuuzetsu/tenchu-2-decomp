#include "model_draw.h"

VECTOR *GetModelWorldPoint(GsCOORDINATE2 *coordinate, SVECTOR *offset)
{
    MATRIX matrix;

    GsGetLw(coordinate, &matrix);
    GsSetLsMatrix(&matrix);
    RotTrans(offset ? offset : &ProjectionOrigin, &ModelWorldPoint, 0);
    return &ModelWorldPoint;
}

SVECTOR *GetModelScreenPoint(GsCOORDINATE2 *coordinate, SVECTOR *offset)
{
    MATRIX matrix;

    GsGetLs(coordinate, &matrix);
    GsSetLsMatrix(&matrix);
    ModelScreenPoint.vz = RotTransPers(offset ? offset : &ProjectionOrigin,
                                       (long *)&ModelScreenPoint, 0, 0) >> 2;
    return &ModelScreenPoint;
}
