#include "actor.h"
#include "map_object.h"

void UnregisterMapObjectCollision(int object)
{
    /* Retail only tests the upper bound; signed negative indices are not rejected. */
    if (object < MapDynamicObjectCount &&
        MapDynamicObjects[object].part.rotation.pad != -1)
        SetModelPartCollision(&MapDynamicObjects[object].part, 0);
}
