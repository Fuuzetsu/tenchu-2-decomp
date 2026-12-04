#include "actor_control.h"
#include "camera.h"
#include "item.h"

int rand(void);

void *SpawnActorCaltrops(Actor *actor)
{
    VECTOR direction;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int i, collision;

    setVector(&direction, CameraReferenceView.vrx - CameraReferenceView.vpx,
        0, CameraReferenceView.vrz - CameraReferenceView.vpz);
    for (i = 0; i < 4; i++) {
        slot = AllocateItem();
        slot->item = ITEM_CALTROPS;
        slot->handler = ITEM_HANDLER_CALTROPS;
        RegisterItem(slot);
        object = &slot->object;
        object->part.coord.coord = IdentityMatrix;
        if ((unsigned int)((unsigned short)actor->motion.action - ACTOR_ACTION_WALL_ITEM_LEFT) < 2) {
            if (actor->motion.action == ACTOR_ACTION_WALL_ITEM_LEFT) {
                position = GetModelWorldPoint(&actor->model->parts[5].coord, 0);
                object->velocity.vx = direction.vx - (direction.vz >> 2) * i;
                object->velocity.vz = direction.vz + (direction.vx >> 2) * i;
            } else {
                position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
                object->velocity.vx = direction.vx + (direction.vz >> 2) * i;
                object->velocity.vz = direction.vz - (direction.vx >> 2) * i;
            }
            *(VECTOR *)object->part.coord.coord.t = *position;
            object->part.coord.coord.t[0] += position->vx - actor->position->vx;
            object->part.coord.coord.t[2] += position->vz - actor->position->vz;
            object->velocity.vy = 0;
            VectorNormal(&object->velocity, &object->velocity);
            object->velocity.vy = 0;
            object->state = (rand() & 255) + 52;
        } else {
            *(VECTOR *)object->part.coord.coord.t = *GetModelWorldPoint(&actor->model->parts[11].coord, 0);
            GetMoveVector(&object->velocity, -1, 0, actor->rotation->vy + i * 256 - 512);
            object->state = (rand() & 255) + 52;
        }
        /* The state word supplies the initial 12-bit fixed-point speed scale. */
        object->velocity.vx = object->velocity.vx * object->state >> 12;
        object->velocity.vy = object->velocity.vy * object->state >> 12;
        object->velocity.vz = object->velocity.vz * object->state >> 12;
        object->owner = actor;
        object->velocity.pad = 16;
        object->part.rotation.pad = -1;
        collision = SetModelPartCollision(&object->part, 1);
        setVector(&ActorCollisions[collision].size, 400, 400, 400);
        ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_CALTROPS;
        ActorCollisions[collision].owner = actor;
    }
    return object;
}

