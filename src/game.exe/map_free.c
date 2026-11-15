#include "map_model.h"

void FreeMap(void)
{
    FreeModelInstance(MapBackground);
    FreeModelInstance(MapSecondBackground);
    FreeModelInstance(MapBackdrop);
    FreeMapObjects();
}
