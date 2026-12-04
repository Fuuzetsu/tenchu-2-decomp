#include "actor_control.h"
#include "camera.h"
#include "item.h"

void *ThrowActorSmokeBomb(Actor *actor)
{
    VECTOR sideways;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int height, collision;
    unsigned short flags, material;

    slot = AllocateItem();
    slot->item = ITEM_SMOKE_BOMB;
    slot->handler = ITEM_HANDLER_SMOKE_BOMB;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    object->part.rotation.vy = actor->rotation->vy;
    object->owner = actor;
    flags = COLLISION_OBJECT | OBJECT_HIT_SMOKE;
    if ((unsigned int)((unsigned short)actor->motion.action - ACTOR_ACTION_WALL_ITEM_LEFT) < 2) {
        setVector(&sideways, CameraReferenceView.vrx - CameraReferenceView.vpx,
            0, CameraReferenceView.vrz - CameraReferenceView.vpz);
        if (actor->motion.action == ACTOR_ACTION_WALL_ITEM_LEFT) {
            position = GetModelWorldPoint(&actor->model->parts[5].coord, 0);
            sideways.vx -= sideways.vz >> 2;
            sideways.vz += sideways.vx >> 2;
        } else {
            position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
            sideways.vx += sideways.vz >> 2;
            sideways.vz -= sideways.vx >> 2;
        }
        *(VECTOR *)object->part.coord.coord.t = *position;
        object->part.coord.coord.t[0] += position->vx - actor->position->vx;
        object->part.coord.coord.t[2] += position->vz - actor->position->vz;
        VectorNormal(&sideways, &object->velocity);
        object->state = 150;
        object->ticks = 0;
        if (GetTerrainHeight(object->part.coord.coord.t[0],
                object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE) == TERRAIN_MISSING)
            *(VECTOR *)object->part.coord.coord.t = *actor->position;
        flags = COLLISION_OBJECT | OBJECT_HIT_SMOKE;
    } else {
        *(VECTOR *)object->part.coord.coord.t = *GetModelWorldPoint(&actor->model->parts[1].coord, 0);
        GetMoveVector(&object->velocity, 1, 0, actor->rotation->vy);
        object->state = 0;
        height = GetTerrainHeight(
            object->part.coord.coord.t[0] + (object->velocity.vx * 3 >> 3),
            object->part.coord.coord.t[1],
            object->part.coord.coord.t[2] + (object->velocity.vz * 3 >> 3), TERRAIN_HEIGHT_SURFACE);
        if (height == TERRAIN_MISSING) {
            height = GetTerrainHeight(object->part.coord.coord.t[0],
                object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE);
        } else {
            object->part.coord.coord.t[0] += object->velocity.vx * 3 >> 3;
            object->part.coord.coord.t[2] += object->velocity.vz * 3 >> 3;
        }
        object->floor_height = height;
        object->part.coord.coord.t[1] = height;
        material = TerrainCurrentNode->material & TERRAIN_CLASS_MASK;
        if (material == TERRAIN_SUBMERGED || material == TERRAIN_WATER)
            object->flags |= ITEM_WATER_CONTACT;
        else
            flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_SMOKE;
        object->ticks = 1;
    }
    object->velocity.vx = object->velocity.vx * object->state >> 12;
    object->velocity.vy = object->velocity.vy * object->state >> 12;
    object->velocity.vz = object->velocity.vz * object->state >> 12;
    object->velocity.pad = 16;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 40, 20, 40);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[object->part.rotation.pad].offset.flags = flags;
    return object;
}
