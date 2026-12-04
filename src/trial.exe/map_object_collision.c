#include "actor.h"
#include "map_object.h"

void RegisterMapObjectCollision(int object)
{
    short width, height, depth;
    int collision, value, half_depth, projection;
    ActorCollision *contact, *contacts;

    if (MapDynamicObjects[object].part.rotation.pad == -1 &&
        MapDynamicObjects[object].kind != MAP_OBJECT_FLAME) {
        MapDynamicObjects[object].part.rotation.pad = -1;
        collision = SetModelPartCollision(&MapDynamicObjects[object].part, 1);
        contacts = ActorCollisions;
        contact = &contacts[collision];
        contact->offset.flags = COLLISION_OBJECT;
        contact->owner = (Actor *)&MapDynamicObjects[object];
        if (MapDynamicObjects[object].kind == MAP_OBJECT_EXPLOSIVE) {
            width = 1000;
            height = 400;
            depth = 1000;
        } else if (MapDynamicObjects[object].kind == MAP_OBJECT_ALARM) {
            value = 1000; /* Half-width before yaw rotation. */
            projection = value * rcos(MapDynamicObjects[object].yaw) >> 12;
            half_depth = 10;
            width = projection - (half_depth * rsin(MapDynamicObjects[object].yaw) >> 12);
            projection = half_depth * rcos(MapDynamicObjects[object].yaw) >> 12;
            depth = projection + (value * rsin(MapDynamicObjects[object].yaw) >> 12);
            height = 500;
            contact->offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID;
        } else if ((unsigned short)(MapDynamicObjects[object].kind - MAP_OBJECT_BREAKING_FLOOR) < 2) {
            width = 1000;
            height = 5;
            depth = 1000;
            contact->offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID;
        } else if (MapDynamicObjects[object].kind == MAP_OBJECT_CUTTABLE) {
            width = 30;
            height = 4000;
            depth = 30;
        } else if (MapDynamicObjects[object].kind == MAP_OBJECT_RANDOM_ITEM_CONTAINER) {
            width = 500;
            height = MapDynamicObjects[object].cell + 300;
            depth = 500;
        } else if (MapDynamicObjects[object].kind == MAP_OBJECT_ITEM_CONTAINER) {
            height = MapDynamicObjects[object].cell + 300;
            value = (MapDynamicObjects[object].yaw >> 10) & 3;
            if (value == 0 || value == 2) {
                width = 1000;
                depth = 500;
            } else {
                width = 500;
                depth = 1000;
            }
        } else if (MapDynamicObjects[object].kind == 13) {
            width = 1000;
            height = MapDynamicObjects[object].cell + 300;
            depth = 1000;
        }
        /* Other kinds use the incoming S4/S3/S0 low halves in the pinned build.
         * Initializing these locals would change the original behavior. */
        setVector(&ActorCollisions[collision].size, width, height, depth);
    }
}
