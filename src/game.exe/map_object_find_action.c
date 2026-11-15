#include "map_object.h"

int FindMapObjectAction(short kind, short target)
{
    short i;
    for (i = 0; i < MapObjectActionCount; i++)
        if (MapObjectActions[i].kind == kind && MapObjectActions[i].target == target)
            break;
    if (i == MapObjectActionCount)
        i = -1;
    return i;
}
