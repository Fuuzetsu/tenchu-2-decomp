#include "item.h"
#include "water_effect.h"

int abs(int value);

int UpdateItemMotion(ItemObject *object)
{
    VECTOR previous;
    SVECTOR direction;
    VECTOR *hit;
    int height, surface;
    int landed = 0, water = 0;

    previous = *(VECTOR *)object->part.coord.coord.t;
    object->part.coord.coord.t[0] += object->velocity.vx;
    object->part.coord.coord.t[1] += object->velocity.vy;
    object->part.coord.coord.t[2] += object->velocity.vz;
    height = surface = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
    if (object->state) {
        if (object->state > 500) {
            setVector(&direction, object->velocity.vx, object->velocity.vy, object->velocity.vz);
            hit = TraverseTerrainRay(&previous, &direction, 0);
            if (hit) {
                setVector((VECTOR *)object->part.coord.coord.t, hit->vx, hit->vy, hit->vz);
                object->state = 0;
                object->velocity.vx = 0;
                object->velocity.vz = 0;
            }
        }
        if (height == TERRAIN_MISSING) {
            object->part.coord.coord.t[0] -= object->velocity.vx;
            object->part.coord.coord.t[2] -= object->velocity.vz;
            if (object->part.coord.coord.t[1] < object->floor_height) {
                object->state = 0;
                object->velocity.vx = 0;
                object->velocity.vz = 0;
            } else
                landed = 1;
            object->part.coord.coord.t[1] -= object->velocity.vy;
        } else {
            object->floor_height = height;
            if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_WATER) {
                water = 1;
                surface = height;
                height = GetTerrainHeight(object->part.coord.coord.t[0], surface + 100,
                    object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
                if (height != TERRAIN_MISSING)
                    object->floor_height = height;
            } else if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED)
                water = 1;
        }
    } else if (height != TERRAIN_MISSING)
        object->floor_height = height;
    object->velocity.vy += object->velocity.pad;
    if (landed || object->part.coord.coord.t[1] >= object->floor_height) {
        object->velocity.pad = 0;
        object->part.coord.coord.t[1] = object->floor_height;
        return ITEM_MOTION_LANDED;
    }
    if (water) {
        if (!(object->flags & ITEM_WATER_CONTACT) && object->part.coord.coord.t[1] >= surface) {
            object->flags |= ITEM_WATER_CONTACT;
            previous.vx = object->part.coord.coord.t[0] + object->velocity.vx;
            previous.vy = object->part.coord.coord.t[1];
            previous.vz = object->part.coord.coord.t[2] + object->velocity.vz;
            SpawnWaterRipple(&previous, 30);
            SpawnWaterSplash(&previous, 1024);
        }
    }
    if (abs(object->part.coord.coord.t[0]) > 0x1000000 ||
        abs(object->part.coord.coord.t[1]) > 0x1000000 ||
        abs(object->part.coord.coord.t[2]) > 0x1000000) {
        object->velocity.pad = 0;
        object->floor_height = object->part.coord.coord.t[1];
        return ITEM_MOTION_OUT_OF_BOUNDS;
    }
    return ITEM_MOTION_AIRBORNE;
}
