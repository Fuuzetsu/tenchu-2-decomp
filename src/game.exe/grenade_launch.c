#include "actor_ai.h"
#include "camera.h"
#include "item.h"

void *ThrowActorGrenade(Actor *actor, VECTOR *direction)
{
    VECTOR sideways;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = ITEM_GRENADE;
    slot->handler = ITEM_HANDLER_GRENADE;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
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
    } else {
        *(VECTOR *)object->part.coord.coord.t = *GetModelWorldPoint(&actor->model->parts[11].coord, 0);
        VectorNormal(direction, &object->velocity);
        object->state = 300;
    }
    if (GetTerrainHeight(object->part.coord.coord.t[0],
            object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE) == TERRAIN_MISSING)
        *(VECTOR *)object->part.coord.coord.t = *actor->position;
    object->velocity.vx = object->velocity.vx * object->state >> 12;
    object->velocity.vy = object->velocity.vy * object->state >> 12;
    object->velocity.vz = object->velocity.vz * object->state >> 12;
    object->owner = actor;
    object->velocity.pad = 16;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_GRENADE;
    return object;
}
