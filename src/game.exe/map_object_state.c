#include "map_object.h"

short MapObjectModelCount = 0;
short MapDynamicObjectCount = 0;
short MapStaticObjectCount = 0;
short MapObjectActionCount = 0;
MapObjectBounds *MapObjectDimensions = 0;
MapDynamicObject *MapDynamicObjects = 0;
MapStaticObject *MapStaticObjects = 0;
MapObjectAction *MapObjectActions = 0;
ModelInstance **MapObjectModels = 0;
