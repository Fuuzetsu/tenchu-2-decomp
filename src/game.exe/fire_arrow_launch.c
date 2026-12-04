#include "actor_ai.h"
#include "item.h"

int rand(void);

void *FireActorFireArrow(Actor *actor, VECTOR *direction)
{
    VECTOR along, up, backward;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int distance, result;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    slot->item = ITEM_FIRE_ARROW;
    slot->handler = ITEM_HANDLER_FIRE_ARROW;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    object->velocity.pad = 4;
    object->owner = actor;
    if (GetTerrainHeight(position->vx, position->vy, position->vz, TERRAIN_HEIGHT_SURFACE) == TERRAIN_MISSING) {
        object->state = 0;
        setVector(&object->velocity, 0, 0, 0);
    } else {
        setVector(&backward, -object->velocity.vx, -object->velocity.vy, -object->velocity.vz);
        object->state = 400;
        distance = direction->pad;
        if (actor == PlayerActor) {
            object->target.actor = FindAimTarget(actor, &object->velocity);
            object->velocity.vx = object->velocity.vx * object->state >> 12;
            object->velocity.vy = object->velocity.vy * object->state >> 12;
            object->velocity.vz = object->velocity.vz * object->state >> 12;
            if (object->target.actor) {
                distance = GetHorizontalDistance(object->owner->position, object->target.actor->position) - 500;
                if (distance < 0)
                    distance = 0;
            }
            if (distance < 0) {
                object->velocity.vy -= 100;
            } else {
                result = SquareRoot0(object->velocity.vx * object->velocity.vx +
                    object->velocity.vz * object->velocity.vz);
                if (result)
                    object->velocity.vy -= ((distance << 4) >> 3) / result;
            }
        } else {
            object->velocity.vx = object->velocity.vx * object->state >> 12;
            object->velocity.vy = object->velocity.vy * object->state >> 12;
            object->velocity.vz = object->velocity.vz * object->state >> 12;
            if (distance < 0) {
                object->velocity.vy -= 100;
            } else if (distance > 2048) {
                distance -= rand() & 8191;
                result = SquareRoot0(object->velocity.vx * object->velocity.vx +
                    object->velocity.vz * object->velocity.vz);
                if (result)
                    object->velocity.vy -= (((distance - 2000) << 4) >> 3) / result;
            }
        }
        if (object->velocity.vx == 0 && object->velocity.vz == 0) {
            setVector(&up, 0, 0, -object->velocity.vy);
        } else {
            setVector(&up, 0, -4096, 0);
        }
        OuterProduct12(&up, &backward, &along);
        VectorNormal(&along, &along);
        OuterProduct12(&backward, &along, &up);
        VectorNormal(&up, &up);
        object->part.coord.coord.m[0][0] = along.vx;
        object->part.coord.coord.m[1][0] = along.vy;
        object->part.coord.coord.m[2][0] = along.vz;
        object->part.coord.coord.m[0][1] = up.vx;
        object->part.coord.coord.m[1][1] = up.vy;
        object->part.coord.coord.m[2][1] = up.vz;
        object->part.coord.coord.m[0][2] = backward.vx;
        object->part.coord.coord.m[1][2] = backward.vy;
        object->part.coord.coord.m[2][2] = backward.vz;
    }
    object->part.rotation.pad = -1;
    result = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[result].size, 400, 200, 400);
    ActorCollisions[result].owner = actor;
    ActorCollisions[result].offset.flags =
        COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_FIRE_ARROW;
    SpawnSmoke((VECTOR *)object->part.coord.coord.t, SMOKE_LONG_PUFF);
    PlayActorSound((VECTOR *)object->part.coord.coord.t, 52);
    return object;
}
