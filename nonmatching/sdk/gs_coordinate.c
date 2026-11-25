#include "model.h"

void GsInitCoordinate2(GsCOORDINATE2 *parent, GsCOORDINATE2 *coordinate)
{
    coordinate->coord = GsIDMATRIX;
    coordinate->super = parent;
    coordinate->flg = 0;
    /* Zero and WORLD (one) have no child link. Reload the stored parent. */
    if ((unsigned int)parent >= 2)
        coordinate->super->sub = coordinate;
}
