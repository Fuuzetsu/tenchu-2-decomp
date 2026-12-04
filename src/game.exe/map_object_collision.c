#include "actor.h"
#include "map_object.h"

void RegisterMapObjectCollision(int object)
{
    short width, depth;
    int collision, half_width, half_depth, projection;
    ActorCollision *contact;

    if (MapDynamicObjects[object].part.rotation.pad == -1) {
        MapDynamicObjects[object].part.rotation.pad = -1;
        collision = SetModelPartCollision(&MapDynamicObjects[object].part, 1);
        if (MapDynamicObjects[object].kind != MAP_OBJECT_ALARM) {
            width = MapObjectDimensions[MapDynamicObjects[object].model].half_width;
            depth = MapObjectDimensions[MapDynamicObjects[object].model].half_depth;
            if (width < depth)
                width = depth;
            if (depth < width)
                depth = width;
        } else {
            half_width = MapObjectDimensions[MapDynamicObjects[object].model].half_width;
            half_depth = MapObjectDimensions[MapDynamicObjects[object].model].half_depth;
            projection = half_width * rcos(MapDynamicObjects[object].yaw) >> 12;
            width = projection - (half_depth * rsin(MapDynamicObjects[object].yaw) >> 12);
            projection = half_depth * rcos(MapDynamicObjects[object].yaw) >> 12;
            depth = projection + (half_width * rsin(MapDynamicObjects[object].yaw) >> 12);
        }
        setVector(&ActorCollisions[collision].size, width,
                  300 - MapObjectDimensions[MapDynamicObjects[object].model].top,
                  depth);
        contact = &ActorCollisions[collision];
        contact->offset.flags = COLLISION_OBJECT;
        contact->owner = (Actor *)&MapDynamicObjects[object];
        /* These keep contact records without blocking actor movement. */
        if (MapDynamicObjects[object].kind == MAP_OBJECT_BREAKABLE_BLOCKER)
            contact->offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID;
        else if (MapDynamicObjects[object].kind == MAP_OBJECT_ALARM)
            contact->offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID;
        else if ((unsigned short)(MapDynamicObjects[object].kind - MAP_OBJECT_BREAKING_FLOOR) < 2)
            contact->offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID;
    }
}
