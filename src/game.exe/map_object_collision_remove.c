#include "actor.h"
#include "map_object.h"

void UnregisterMapObjectCollision(int object)
{
    if (object < MapDynamicObjectCount &&
        MapDynamicObjects[object].part.rotation.pad != -1)
        SetModelPartCollision(&MapDynamicObjects[object].part, 0);
}
